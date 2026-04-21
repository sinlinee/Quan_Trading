"""作用：作为后端服务启动入口，创建并运行 Flask 应用。"""

from core.app_factory import create_app


app = create_app()


if __name__ == "__main__":
    runtime_config = app.config["RUNTIME_CONFIG"]
    app.run(
        host=runtime_config.host,
        port=runtime_config.port,
        debug=runtime_config.debug,
    )
