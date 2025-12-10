import os
from flask_app import create_app


def main():
	app = create_app()
	app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 8080)), use_reloader=True, debug=True)


if __name__ == "__main__":
	main()

