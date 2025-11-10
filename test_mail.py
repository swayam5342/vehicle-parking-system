from flask import Flask
from flask_mail import Mail, Message

# --- CONFIGURATION ---
# IMPORTANT: The MAIL_DEFAULT_SENDER setting is what resolves your error.
SENDER_EMAIL = 'bjshsh660@gmail.com' 

app = Flask(__name__)
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = SENDER_EMAIL # This is the login username
app.config['MAIL_PASSWORD'] = 'vtsm xbiw mtmo dtxp' # Your App Password
app.config['MAIL_DEFAULT_SENDER'] = SENDER_EMAIL # <-- FIX #1: Sets the default 'From' address

mail = Mail(app)

# --- ROUTE ---
@app.route('/')
def send_email():
    try:
        # Create the message instance. Note: the sender is now optional
        # because of MAIL_DEFAULT_SENDER set above.
        msg = Message(
            'Hello from Flask-Mail',
            recipients=['swayamsb50@gmail.com'],
            body='This is a test email sent from Flask-Mail!'
        )
        
        # We also need to explicitly push an application context when
        # running the application directly like this.
        with app.app_context():
            mail.send(msg)
            
        return 'Email sent successfully! Check the inbox for swayamsb50@gmail.com.'
    
    except Exception as e:
        # Log the error for debugging purposes
        print(f"Error sending email: {e}")
        return f'Email sending failed. Error details: {e}', 500

if __name__ == '__main__':
    # Flask-Mail often requires the app_context to be pushed for mail.send()
    # to find all the configuration when called in a route.
    app.run(debug=True)