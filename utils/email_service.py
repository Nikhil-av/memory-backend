import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import current_app

class EmailService:
    @staticmethod
    def send_email(to_email, subject, body_html, body_text=None):
        """Send email using Gmail SMTP"""
        try:
            sender_email = current_app.config['EMAIL_SENDER']
            sender_password = current_app.config['EMAIL_PASSWORD']
            smtp_server = current_app.config['EMAIL_SMTP_SERVER']
            smtp_port = current_app.config['EMAIL_SMTP_PORT']
            from_name = current_app.config['EMAIL_FROM_NAME']
            
            # Create message
            message = MIMEMultipart('alternative')
            message['Subject'] = subject
            message['From'] = f"{from_name} <{sender_email}>"
            message['To'] = to_email
            
            # Add text and HTML versions
            if body_text:
                part1 = MIMEText(body_text, 'plain')
                message.attach(part1)
            
            part2 = MIMEText(body_html, 'html')
            message.attach(part2)
            
            # Send email
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()  # Secure connection
                server.login(sender_email, sender_password)
                server.sendmail(sender_email, to_email, message.as_string())
            
            print(f"✅ Email sent successfully to {to_email}")
            return {'success': True}
            
        except Exception as e:
            print(f"❌ Email sending failed: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def send_otp_email(to_email, otp, purpose='verification'):
        """Send OTP email"""
        if purpose == 'verification':
            subject = "Verify Your Email - OTP"
            body_html = f"""
            <html>
              <body style="font-family: Arial, sans-serif; padding: 20px;">
                <div style="max-width: 600px; margin: 0 auto; background-color: #f9f9f9; padding: 20px; border-radius: 10px;">
                  <h2 style="color: #333;">Email Verification</h2>
                  <p>Thank you for registering with Intelligent Files!</p>
                  <p>Your verification code is:</p>
                  <div style="background-color: #007bff; color: white; padding: 15px; text-align: center; font-size: 32px; font-weight: bold; border-radius: 5px; letter-spacing: 5px;">
                    {otp}
                  </div>
                  <p style="margin-top: 20px;">This code will expire in 10 minutes.</p>
                  <p style="color: #666; font-size: 12px;">If you didn't request this, please ignore this email.</p>
                </div>
              </body>
            </html>
            """
        else:  # forgot password
            subject = "Reset Your Password - OTP"
            body_html = f"""
            <html>
              <body style="font-family: Arial, sans-serif; padding: 20px;">
                <div style="max-width: 600px; margin: 0 auto; background-color: #f9f9f9; padding: 20px; border-radius: 10px;">
                  <h2 style="color: #333;">Password Reset Request</h2>
                  <p>We received a request to reset your password.</p>
                  <p>Your password reset code is:</p>
                  <div style="background-color: #dc3545; color: white; padding: 15px; text-align: center; font-size: 32px; font-weight: bold; border-radius: 5px; letter-spacing: 5px;">
                    {otp}
                  </div>
                  <p style="margin-top: 20px;">This code will expire in 10 minutes.</p>
                  <p style="color: #666; font-size: 12px;">If you didn't request this, please ignore this email and your password will remain unchanged.</p>
                </div>
              </body>
            </html>
            """
        
        body_text = f"Your OTP code is: {otp}. This code expires in 10 minutes."
        
        return EmailService.send_email(to_email, subject, body_html, body_text)
    
    @staticmethod
    def send_welcome_email(to_email, username):
        """Send welcome email after successful verification"""
        subject = "Welcome to Intelligent Files!"
        body_html = f"""
        <html>
          <body style="font-family: Arial, sans-serif; padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background-color: #f9f9f9; padding: 20px; border-radius: 10px;">
              <h2 style="color: #28a745;">Welcome, {username}! 🎉</h2>
              <p>Your email has been verified successfully!</p>
              <p>You can now:</p>
              <ul>
                <li>Upload and manage your documents</li>
                <li>Use AI-powered intelligent search</li>
                <li>Get instant answers from your files</li>
              </ul>
              <p style="margin-top: 20px;">Happy exploring!</p>
              <p>- The Intelligent Files Team</p>
            </div>
          </body>
        </html>
        """
        body_text = f"Welcome {username}! Your email has been verified. Start using Intelligent Files now!"
        
        return EmailService.send_email(to_email, subject, body_html, body_text)
    
    @staticmethod
    def send_password_changed_email(to_email, username):
        """Send confirmation email after password change"""
        subject = "Password Changed Successfully"
        body_html = f"""
        <html>
          <body style="font-family: Arial, sans-serif; padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background-color: #f9f9f9; padding: 20px; border-radius: 10px;">
              <h2 style="color: #333;">Password Changed</h2>
              <p>Hi {username},</p>
              <p>Your password has been changed successfully.</p>
              <p style="color: #dc3545; font-weight: bold;">If you didn't make this change, please contact support immediately.</p>
              <p style="margin-top: 20px;">- The Intelligent Files Team</p>
            </div>
          </body>
        </html>
        """
        body_text = f"Hi {username}, your password has been changed successfully."
        
        return EmailService.send_email(to_email, subject, body_html, body_text)
