import os
from dotenv import load_dotenv

def load_environment():
    """Load environment variables from .env file"""
    load_dotenv()
    
    # Return environment variables with defaults
    env_vars = {
        'SECRET_KEY': os.getenv('SECRET_KEY', 'your-default-secret-key-change-this'),
        'SMTP_SERVER': os.getenv('SMTP_SERVER', 'smtp.gmail.com'),
        'SMTP_PORT': int(os.getenv('SMTP_PORT', '587')),
        'EMAIL_ADDRESS': os.getenv('EMAIL_ADDRESS'),
        'EMAIL_PASSWORD': os.getenv('EMAIL_PASSWORD')
    }
    
    return env_vars

if __name__ == "__main__":
    env_vars = load_environment()
    print("Environment variables loaded:")
    for key, value in env_vars.items():
        print(f"{key}: {value}")