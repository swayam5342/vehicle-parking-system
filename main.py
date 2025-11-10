from app import create_app
from app.config import  DevelopmentConfig

app,celeary  = create_app(config_class=DevelopmentConfig)

if __name__ == "__main__":
    app.run(debug=True)
