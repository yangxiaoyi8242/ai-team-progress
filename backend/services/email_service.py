import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import current_app

class EmailService:
    """邮件服务"""
    
    def __init__(self):
        self.smtp_server = current_app.config['EMAIL_SMTP_SERVER']
        self.smtp_port = current_app.config['EMAIL_SMTP_PORT']
        self.username = current_app.config['EMAIL_USERNAME']
        self.password = current_app.config['EMAIL_PASSWORD']
        self.sender = current_app.config['EMAIL_SENDER']
    
    def send_reminder_email(self, to_email, username, reminder_type='normal'):
        """发送提醒邮件"""
        # 构建邮件内容
        subject, body = self._build_reminder_email(username, reminder_type)
        
        # 发送邮件
        self._send_email(to_email, subject, body)
    
    def _build_reminder_email(self, username, reminder_type):
        """构建提醒邮件内容"""
        subject = "【项目进度提醒】请及时提交今日进度"
        
        if reminder_type == 'normal':
            body = f"尊敬的{username}：\n\n"
            body += "您好！今天的项目进度尚未提交，请及时登录系统完成进度上报。\n\n"
            body += "登录地址：http://localhost:5000\n"
            body += "用户名：您的用户名\n\n"
            body += "感谢您的配合！\n\n"
            body += "项目管理团队"
        
        elif reminder_type == 'warning':
            body = f"尊敬的{username}：\n\n"
            body += "您好！您已连续2天未提交项目进度，请尽快登录系统完成进度上报。\n\n"
            body += "登录地址：http://localhost:5000\n"
            body += "用户名：您的用户名\n\n"
            body += "请务必在今天内完成进度上报，以免影响项目整体进度。\n\n"
            body += "感谢您的配合！\n\n"
            body += "项目管理团队"
        
        elif reminder_type == 'serious':
            body = f"尊敬的{username}：\n\n"
            body += "您好！您已连续3天未提交项目进度，这已经影响到项目的整体推进。\n\n"
            body += "请立即登录系统完成进度上报，并与项目负责人联系说明情况。\n\n"
            body += "登录地址：http://localhost:5000\n"
            body += "用户名：您的用户名\n\n"
            body += "请务必在今天内完成进度上报，否则将影响您的绩效考核。\n\n"
            body += "感谢您的配合！\n\n"
            body += "项目管理团队"
        
        elif reminder_type == 'lagging':
            body = f"尊敬的{username}：\n\n"
            body += "您好！您负责的任务进度滞后，请及时更新进度并加快推进。\n\n"
            body += "登录地址：http://localhost:5000\n"
            body += "用户名：您的用户名\n\n"
            body += "请检查任务进度，如有困难请及时与项目负责人沟通。\n\n"
            body += "感谢您的配合！\n\n"
            body += "项目管理团队"
        
        else:
            body = f"尊敬的{username}：\n\n"
            body += "您好！请及时登录系统查看项目最新动态。\n\n"
            body += "登录地址：http://localhost:5000\n"
            body += "用户名：您的用户名\n\n"
            body += "感谢您的配合！\n\n"
            body += "项目管理团队"
        
        return subject, body
    
    def _send_email(self, to_email, subject, body):
        """发送邮件"""
        # 创建邮件
        msg = MIMEMultipart()
        msg['From'] = self.sender
        msg['To'] = to_email
        msg['Subject'] = subject
        
        # 添加邮件正文
        msg.attach(MIMEText(body, 'plain', 'utf-8'))
        
        # 发送邮件
        try:
            with smtplib.SMTP_SSL(self.smtp_server, self.smtp_port) as server:
                server.login(self.username, self.password)
                server.send_message(msg)
            print(f"邮件发送成功：{to_email}")
        except Exception as e:
            print(f"邮件发送失败：{e}")
            raise Exception(f"邮件发送失败：{e}")
