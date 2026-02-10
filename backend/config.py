import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class Config:
    # 基本配置
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key')
    DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'
    
    # 数据库配置
    basedir = os.path.abspath(os.path.dirname(__file__))
    database_path = os.path.join(basedir, '..', 'database', 'progress.db')
    SQLALCHEMY_DATABASE_URI = f'sqlite:///{database_path}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # JWT配置
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'jwt-secret-key')
    JWT_ACCESS_TOKEN_EXPIRES = 3600  # 1小时
    
    # 企业微信配置
    WECOM_CORP_ID = os.getenv('WECOM_CORP_ID', '')
    WECOM_APP_SECRET = os.getenv('WECOM_APP_SECRET', '')
    WECOM_AGENT_ID = os.getenv('WECOM_AGENT_ID', '')
    
    # 大模型API配置
    LLM_API_KEY = os.getenv('LLM_API_KEY', '')
    LLM_API_URL = os.getenv('LLM_API_URL', 'https://api.example.com/llm')
    LLM_MODEL = os.getenv('LLM_MODEL', 'gpt-3.5-turbo')
    
    # 邮箱配置
    EMAIL_SMTP_SERVER = os.getenv('EMAIL_SMTP_SERVER', 'smtp.163.com')
    EMAIL_SMTP_PORT = int(os.getenv('EMAIL_SMTP_PORT', '465'))
    EMAIL_USERNAME = os.getenv('EMAIL_USERNAME', '')
    EMAIL_PASSWORD = os.getenv('EMAIL_PASSWORD', '')
    EMAIL_SENDER = os.getenv('EMAIL_SENDER', '')
    
    # 企业微信盘配置
    WECOM_DRIVE_ROOT_FOLDER = '项目AI管理'
    WECOM_DRIVE_WEEKLY_FOLDER = '周度任务'
    
    # 定时任务配置
    SCHEDULER_API_ENABLED = True
