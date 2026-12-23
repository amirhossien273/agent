from typing import Annotated

from fastapi import Depends

from app.controllers.agent_controller import AgentController
from app.controllers.ai_model_controller import AIModelController
from app.controllers.auth_controller import AuthController
from app.controllers.configuration_controller import ConfigurationController
from app.controllers.content_controller import ContentController
from app.controllers.conversation_controller import ConversationController
from app.controllers.growth_controller import GrowthController
from app.controllers.media_controller import MediaController
from app.controllers.report_controller import ReportController
from app.controllers.strategy_controller import StrategyController
from app.controllers.task_controller import TaskController
from app.controllers.user_controller import UserController
from app.controllers.website_controller import WebsiteController
from app.controllers.workflow_controller import WorkflowController
from app.controllers.workspace_controller import WorkspaceController
from app.dependencies.request import DB
from app.repositories.agent_repository import AgentRepository
from app.repositories.ai_model_repository import AIModelRepository
from app.repositories.content_repository import ContentRepository
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.growth_repository import GrowthReportRepository
from app.repositories.media_repository import MediaRepository
from app.repositories.report_repository import ReportRepository
from app.repositories.strategy_repository import StrategyRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from app.repositories.website_repository import WebsiteRepository
from app.repositories.workflow_repository import WorkflowRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.services.agent_service import AgentService
from app.services.ai_model_service import AIModelService
from app.services.auth_service import AuthService
from app.services.configuration_service import ConfigurationService
from app.services.content_service import ContentService
from app.services.content_strategy_service import ContentStrategyService
from app.services.conversation_service import ConversationService
from app.services.growth_service import GrowthService
from app.services.media_service import MediaService
from app.services.report_service import ReportService
from app.services.task_service import TaskService
from app.services.user_service import UserService
from app.services.website_service import WebsiteService
from app.services.workflow_service import WorkflowService
from app.services.workspace_service import WorkspaceService


def provide_auth_controller(db: DB) -> AuthController:
    return AuthController(AuthService(UserRepository(db)))


AuthControllerDep = Annotated[AuthController, Depends(provide_auth_controller)]


def provide_user_controller(db: DB) -> UserController:
    return UserController(UserService(UserRepository(db)))


UserControllerDep = Annotated[UserController, Depends(provide_user_controller)]


def provide_workspace_controller(db: DB) -> WorkspaceController:
    return WorkspaceController(WorkspaceService(WorkspaceRepository(db)))


WorkspaceControllerDep = Annotated[
    WorkspaceController, Depends(provide_workspace_controller)
]


def provide_website_controller(db: DB) -> WebsiteController:
    return WebsiteController(WebsiteService(WebsiteRepository(db)))


WebsiteControllerDep = Annotated[WebsiteController, Depends(provide_website_controller)]


def provide_agent_controller(db: DB) -> AgentController:
    return AgentController(AgentService(AgentRepository(db)))


AgentControllerDep = Annotated[AgentController, Depends(provide_agent_controller)]


def provide_conversation_controller(db: DB) -> ConversationController:
    return ConversationController(ConversationService(ConversationRepository(db)))


ConversationControllerDep = Annotated[
    ConversationController, Depends(provide_conversation_controller)
]


def provide_configuration_controller(db: DB) -> ConfigurationController:
    return ConfigurationController(ConfigurationService(WorkspaceRepository(db)))


ConfigurationControllerDep = Annotated[
    ConfigurationController, Depends(provide_configuration_controller)
]


def provide_report_controller(db: DB) -> ReportController:
    return ReportController(ReportService(ReportRepository(db)))


ReportControllerDep = Annotated[ReportController, Depends(provide_report_controller)]


def provide_task_controller(db: DB) -> TaskController:
    return TaskController(TaskService(TaskRepository(db)))


TaskControllerDep = Annotated[TaskController, Depends(provide_task_controller)]


def provide_content_controller(db: DB) -> ContentController:
    return ContentController(ContentService(ContentRepository(db)))


ContentControllerDep = Annotated[ContentController, Depends(provide_content_controller)]


def provide_media_controller(db: DB) -> MediaController:
    return MediaController(MediaService(MediaRepository(db)))


MediaControllerDep = Annotated[MediaController, Depends(provide_media_controller)]


def provide_ai_model_controller(db: DB) -> AIModelController:
    return AIModelController(AIModelService(AIModelRepository(db)))


AIModelControllerDep = Annotated[AIModelController, Depends(provide_ai_model_controller)]


def provide_strategy_controller(db: DB) -> StrategyController:
    return StrategyController(ContentStrategyService(StrategyRepository(db)))


StrategyControllerDep = Annotated[StrategyController, Depends(provide_strategy_controller)]


def provide_workflow_controller(db: DB) -> WorkflowController:
    return WorkflowController(WorkflowService(WorkflowRepository(db)))

WorkflowControllerDep = Annotated[WorkflowController, Depends(provide_workflow_controller)]


def provide_growth_controller(db: DB) -> GrowthController:
    return GrowthController(GrowthService(GrowthReportRepository(db)))


GrowthControllerDep = Annotated[GrowthController, Depends(provide_growth_controller)]
