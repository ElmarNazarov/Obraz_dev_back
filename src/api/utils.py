from fastapi import APIRouter


def include_routers(main_router: APIRouter, *sub_routers: APIRouter):
    for r in sub_routers:
        main_router.include_router(r)
