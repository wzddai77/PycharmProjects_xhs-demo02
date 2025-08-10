from app import create_app
from dotenv import load_dotenv, find_dotenv
load_dotenv()  # 默认会在当前工作目录查找 .env

import os

app = create_app()

if __name__ == "__main__":

    load_dotenv(find_dotenv())  # 自动查找并加载项目根目录的 .env
    print("[ENV CHECK] MYSQL_HOST =", os.getenv("MYSQL_HOST"))
    print("[ENV CHECK] MYSQL_DATABASE =", os.getenv("MYSQL_DATABASE"))
    # 生产环境请关掉 debug
    app.run(host="0.0.0.0", port=5000, debug=True)
