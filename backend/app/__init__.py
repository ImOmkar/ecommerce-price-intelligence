
from flask import Flask

from app.config import Config
from app.extensions import db, migrate, cors



def create_app(config_class=Config):
    app = Flask(__name__)

    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    
    from app import models

    cors.init_app(
        app,
        resources={
            r"/api/*": {
                "origins": app.config["FRONTEND_URL"]
            }
        }
    )

    # Register blueprints
    from app.routes.health import health_bp
    app.register_blueprint(health_bp)
    
    # search blueprint
    from app.routes.search import search_bp
    app.register_blueprint(search_bp)
    
    # price history blueprint
    from app.routes.price_history import price_history_bp
    app.register_blueprint(price_history_bp)
    
    # product blueprint
    from app.routes.product import product_bp
    app.register_blueprint(product_bp)
    
    # offers blueprint
    from app.routes.offers import offers_bp
    app.register_blueprint(offers_bp)

    return app
