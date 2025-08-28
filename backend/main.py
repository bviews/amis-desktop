from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi_amis_admin.amis.components import App as AmisApp
from fastapi_amis_admin.amis.components import Page as AmisPage
from sqlmodel import SQLModel
from starlette.responses import RedirectResponse

from .core.globals import site
from .core.settings import settings

app = FastAPI(debug=settings.debug)

# 覆盖 fastapi-amis-admin 默认模板路径为本地 templates
templates_dir = Path(__file__).resolve().parent / "templates"
AmisPage.__default_template_path__ = str(templates_dir / "page.html")
AmisApp.__default_template_path__ = str(templates_dir / "app.html")

# 安装应用
from .apps import demo

demo.setup(app.router,site)

# 挂载后台管理系统
site.mount_app(app)

# 挂载本地静态资源目录
static_dir = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=static_dir), name="static")

# 注意1: site.mount_app会默认添加site.db的session会话上下文中间件,如果你使用了其他的数据库连接,请自行添加.例如:
# from core.globals import sync_db
# app.add_middleware(sync_db.asgi_middleware) # 注意中间件的注册顺序.

# 注意2: 非请求上下文中,请自行创建session会话,例如:定时任务,测试脚本等.
# from core.globals import async_db
# async with async_db():
#     async_db.async_get(...)
#     async_db.session.get(...)
#     # do something

@app.on_event("startup")
async def startup():
    await site.db.async_run_sync(SQLModel.metadata.create_all, is_session=False)

    pass


@app.get('/')
async def index():
    return RedirectResponse(url=site.router_path)
