import os

c = get_config()  # noqa: F821 - provided by Jupyter when it loads this file

c.ServerApp.ip = "0.0.0.0"
c.ServerApp.port = 8888
c.ServerApp.root_dir = os.path.abspath("notebooks")
c.ServerApp.port_retries = 0  # stop with an error if the port is taken
