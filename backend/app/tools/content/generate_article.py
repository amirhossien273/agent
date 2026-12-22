from app.schemas.content_schema import ContentInput
from app.tools.base import BaseTool
from app.tools.content.generate_document import generate_document

tool = BaseTool(
    "generate_article",
    "Generate and save a blog article locally.",
    ContentInput,
    generate_document,
    "local",
    "editor",
)
