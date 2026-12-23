import re
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    ValidationError,
    field_validator,
)

from app.agents.context import ContextBuilder
from app.agents.prompts import PLAN_INSTRUCTIONS, PLAN_TOOL
from app.entities import Agent, Task, Website, Workspace
from app.exceptions.domain import AppError
from app.schemas.content_schema import ContentInput
from app.schemas.task_schema import TaskInput
from app.services.access import Scope
from app.tools.base import BaseTool
from app.tools.registry import parse_plan_arguments, registry

MAX_STEPS = 12


class StepInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tool: Annotated[str, Field(min_length=1, max_length=80)]
    arguments: dict[str, JsonValue] = Field(default_factory=dict)


class ModelStep(BaseModel):
    tool: str
    arguments_json: str

    @field_validator("tool")
    @classmethod
    def registered_name(cls, value: str) -> str:
        return value.removeprefix("functions.")


class ModelPlan(BaseModel):
    steps: list[ModelStep]


class ExecutionPolicy:
    def __init__(
        self, scope: Scope, website: Website, workspace: Workspace, agent: Agent | None
    ):
        self.scope = scope
        self.website = website
        self.workspace = workspace
        self.agent = agent

    def authorize(self, tool: BaseTool) -> None:
        self.scope.require(tool.permission)
        if bool(self.agent and self.agent.kind == "growth") != (
            tool.name == "collect_growth_report"
        ):
            raise AppError(
                403,
                "growth_tool_blocked",
                "Growth analysts can only collect performance data.",
            )
        if self.agent and self.agent.kind == "workflow":
            raise AppError(
                403,
                "workflow_tool_blocked",
                "The process manager coordinates workflow tasks only.",
            )
        if bool(self.agent and self.agent.kind == "strategy") != (
            tool.name == "generate_content_strategy"
        ):
            raise AppError(
                403, "strategy_tool_blocked", "Strategy agents can only plan content."
            )
        if self.agent and self.agent.kind == "seo" and tool.policy != "read":
            raise AppError(
                403, "tool_blocked", "SEO agents may only use read-only tools."
            )
        if tool.name == "audit_website_seo" and (
            not self.agent or self.agent.kind != "seo"
        ):
            raise AppError(403, "seo_agent_required", "Select an SEO agent.")
        if not self.website.active:
            raise AppError(
                409, "website_inactive", "The WordPress connection is inactive."
            )
        blocked = set(self.website.restrictions.get("blocked_tools", []))
        blocked.update(self.workspace.policy.get("blocked_tools", []))
        if tool.name in blocked or (
            self.agent
            and self.agent.allowed_tools
            and tool.name not in self.agent.allowed_tools
        ):
            raise AppError(
                403,
                "tool_blocked",
                "The tool is blocked by workspace, agent, or website policy.",
            )

    def needs_approval(self, task: Task, tool: BaseTool) -> bool:
        if tool.policy == "approval" or (
            task.payload["action"] == "agent" and tool.remote_write
        ):
            return True
        return tool.remote_write and (
            task.mode == "review"
            or any(item["tool"] == "generate_image" for item in (task.plan or []))
            or tool.name not in self.workspace.policy.get("automatic_tools", [])
        )


def step(tool: str, **arguments) -> StepInput:
    return StepInput(tool=tool, arguments=arguments)


def structured_plan(body: TaskInput, default_status: str = "draft") -> list[StepInput]:
    params = body.parameters
    if body.action == "growth_report":
        return [step("collect_growth_report", **params)]
    if body.action in {"content_strategy", "site_readiness"}:
        return [
            step(
                "generate_content_strategy",
                **{**params, "assessment_only": body.action == "site_readiness"},
            )
        ]
    if body.action == "seo_audit":
        return [step("audit_website_seo", **params)]
    if body.action in {"seo_remediation", "strategy_revision"}:
        collection = params["collection"]
        return [
            step(
                "prepare_wordpress_edit",
                collection=collection,
                remote_id=params["remote_id"],
                instructions=body.instruction,
            ),
            step(
                "update_wordpress_page"
                if collection == "pages"
                else "update_wordpress_post",
                source_step=0,
            ),
        ]
    if body.action in {"generate_content", "create_post", "create_page"}:
        brief = ContentInput.model_validate({"status": default_status, **params})
        if body.action == "create_page" and "content_type" not in params:
            brief.content_type = "custom"
        values = brief.model_dump(mode="json")
        name = (
            "generate_article"
            if brief.content_type == "article"
            else "generate_page_content"
        )
        remote = body.action in {"create_post", "create_page"}
        plan = [step("analyze_website")] if remote else []
        if brief.internal_links:
            plan.append(
                step(
                    "generate_internal_link_suggestions",
                    search=(brief.primary_keyword or brief.topic)[:180],
                )
            )
        plan.extend([step("generate_content_outline", **values), step(name, **values)])
        if brief.generate_image:
            image_step = len(plan)
            plan.append(step("generate_image", featured=True))
            if remote:
                plan.append(step("upload_wordpress_media", source_step=image_step))
        if remote:
            plan.append(
                step(
                    "create_wordpress_post"
                    if body.action == "create_post"
                    else "create_wordpress_page"
                )
            )
            if brief.status != "draft":
                plan.append(step("publish_content", status=brief.status))
        return plan
    if body.action == "sync_content":
        collection = params.get("collection")
        if collection not in ("posts", "pages"):
            raise AppError(422, "invalid_collection", "Select posts or pages.")
        return [
            step(
                "create_wordpress_post"
                if collection == "posts"
                else "create_wordpress_page",
                content_id=params.get("content_id"),
            )
        ]
    mapped = {
        "generate_image": "generate_image",
        "publish_content": "publish_content",
        "schedule_content": "schedule_content",
        "upload_media": "upload_wordpress_media",
    }
    return [step(mapped[body.action], **params)]


def validate_plan(plan: list[StepInput], policy: ExecutionPolicy) -> list[dict]:
    if not 1 <= len(plan) <= MAX_STEPS:
        raise AppError(
            422,
            "invalid_plan_length",
            "The execution plan must have between 1 and 12 steps.",
        )
    output = []
    for item in plan:
        tool = registry.get(item.tool)
        policy.authorize(tool)
        args = tool.parse(item.arguments)
        output.append(
            {
                "tool": tool.name,
                "arguments": args.model_dump(mode="json"),
                "policy": tool.policy,
                "description": tool.description,
            }
        )
    return output


def chat_plan(
    plan: list[StepInput], policy: ExecutionPolicy, prompt: str
) -> list[dict]:
    output = validate_plan(plan, policy)
    edit_sources = {"update_wordpress_page": "pages", "update_wordpress_post": "posts"}
    creation_sources = {
        "create_wordpress_page": {"generate_page_content"},
        "create_wordpress_post": {"generate_article"},
    }
    preparation = {
        "prepare_wordpress_edit",
        "generate_article",
        "generate_page_content",
        "generate_image",
    }
    used = set()
    uploaded_images = set()
    started_writes = False
    invalid = AppError(
        422,
        "invalid_plan",
        "The model did not prepare a matching WordPress preview. Rephrase the request and retry.",
    )
    prompt = prompt.casefold().replace("\u200c", " ")
    prompt = prompt.translate(
        str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
    )
    asks_edit = re.search(
        r"\b(edit|update|rewrite|revise)\b|ویرایش|بازنویسی|اصلاح|به\s*روز|حرفه ای تر",
        prompt,
    )
    asks_create = re.search(
        r"\b(create|draft a|new (page|post|article))\b|بساز|ایجاد کن|بنویس", prompt
    )
    explicit_actions = {
        "publish_content": r"\b(publish|make public|make private)\b|منتشر|انتشار|خصوصی کن",
        "schedule_content": r"\b(schedule|publish on|publish at)\b|زمان بندی|زمان انتشار",
        "trash_content": r"\b(trash|delete|remove)\b|زباله دان|حذف کن",
    }
    for position, item in enumerate(output):
        name, args = item["tool"], item["arguments"]
        if started_writes and name in preparation:
            raise invalid
        started_writes = started_writes or registry.get(name).remote_write
        if name in explicit_actions and not re.search(explicit_actions[name], prompt):
            raise AppError(
                422,
                "invalid_plan",
                "The model proposed a publication or removal action without an explicit request.",
            )
        if name == "generate_page_content" and args["content_type"] == "article":
            args["content_type"] = "custom"
        if (
            name == "prepare_wordpress_edit"
            and args.get("remote_id")
            and not re.search(rf"(?<!\d){args['remote_id']}(?!\d)", prompt)
        ):
            raise invalid
        if name == "upload_wordpress_media" and not args.get("media_id"):
            sources = [
                index
                for index, previous in enumerate(output[:position])
                if previous["tool"] == "generate_image" and index not in uploaded_images
            ]
            image_source = args.get("source_step")
            if image_source is None and sources:
                image_source = sources[0]
            if image_source not in sources:
                raise invalid
            args["source_step"] = image_source
            uploaded_images.add(image_source)
        if name not in edit_sources and name not in creation_sources:
            continue
        if args.get("content_id") or (
            name in creation_sources and asks_edit and not asks_create
        ):
            raise invalid
        sources = []
        for index, previous in enumerate(output[:position]):
            if name in edit_sources:
                matches = (
                    previous["tool"] == "prepare_wordpress_edit"
                    and previous["arguments"]["collection"] == edit_sources[name]
                )
            else:
                matches = previous["tool"] in creation_sources[name]
            if matches and index not in used:
                sources.append(index)
        source = args.get("source_step")
        if source is None and len(sources) == 1:
            source = sources[0]
        if source not in sources:
            raise invalid
        args["source_step"] = source
        used.add(source)
    return output


class AgentPlanner:
    async def plan(
        self, db, task: Task, site: Website, policy: ExecutionPolicy
    ) -> list[dict]:
        body = TaskInput.model_validate(task.payload)
        try:
            if body.action != "agent":
                return validate_plan(structured_plan(body, site.default_status), policy)
            from app.services.ai_service import provider_for

            ai = (
                await provider_for(db, site, task.id, body.model_id)
                if body.model_id
                else await provider_for(db, site, task.id)
            )
            context = await ContextBuilder().build(db, task, site, policy.agent)
            names = set()
            for tool in registry.tools.values():
                try:
                    policy.authorize(tool)
                    names.add(tool.name)
                except AppError:
                    continue
            context["registered_tools"] = registry.catalog(names)
            proposal = await ai.execute_tool_call(PLAN_INSTRUCTIONS, context, PLAN_TOOL)
            parsed = ModelPlan.model_validate(proposal)
            return chat_plan(
                [
                    step(item.tool, **parse_plan_arguments(item.arguments_json))
                    for item in parsed.steps
                ],
                policy,
                body.instruction,
            )
        except (ValidationError, TypeError) as error:
            raise AppError(
                422,
                "invalid_plan",
                "The request or model plan did not match the available tools.",
            ) from error
