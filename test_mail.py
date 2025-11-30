from flask import Flask
from flask_mail import Mail, Message


SENDER_EMAIL = "your mail

app = Flask(__name__)
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = SENDER_EMAIL 
app.config['MAIL_PASSWORD'] = '' # Your App Password
app.config['MAIL_DEFAULT_SENDER'] = SENDER_EMAIL

mail = Mail(app)


@app.route('/')
def send_email():
    try:
        msg = Message(
            'Hello from Flask-Mail',
            recipients=['swayamsb50@gmail.com'],
            body='This is a test email sent from Flask-Mail!'
        )
        
        with app.app_context():
            mail.send(msg)
            
        return 'Email sent successfully! Check the inbox for swayamsb50@gmail.com.'
    
    except Exception as e:
        # Log the error for debugging purposes
        print(f"Error sending email: {e}")
        return f'Email sending failed. Error details: {e}', 500

if __name__ == '__main__':
    app.run(debug=True)
