c = get_config()  # noqa: F821 - provided by Jupyter when it loads this file

c.ServerApp.ip = "127.0.0.1"
c.ServerApp.port = 9999
c.ServerApp.root_dir = "/data/does-not-exist"
