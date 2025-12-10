import os
from flask import Flask
from flask_failsafe import failsafe

# --------------------------------------------------
# Create a Failsafe Web Application
# --------------------------------------------------
@failsafe
def create_app():
    template_path = os.path.dirname(os.path.dirname(os.path.abspath(os.path.dirname(__file__))))
    template_path = os.path.join(template_path, 'FrontEnd')
    #template_path = os.path.join(template_path, 'templates')
    app = Flask(__name__, template_folder=template_path)

    with app.app_context():
        from . import routes
        return app
