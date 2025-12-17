from fastapi import APIRouter

router = APIRouter()


@router.get("/")
async def hello() -> dict[str, str]:
    """Hello 接口"""
    return {"message": "Hello from agent-platform!"}


@router.get("/hello")
async def hello_endpoint() -> dict[str, str]:
    """Hello World 接口"""
    return {"message": "Hello, World!"}

