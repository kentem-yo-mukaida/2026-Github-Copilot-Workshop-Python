from flask import Flask, jsonify, render_template

from config import Config
from models.timer import PomodoroTimer
from services.pomodoro_service import PomodoroService


def create_app(config_class=Config):
	app = Flask(__name__)
	app.config.from_object(config_class)

	timer = PomodoroTimer(
		work_time_seconds=app.config["WORK_TIME_SECONDS"],
		break_time_seconds=app.config["BREAK_TIME_SECONDS"],
	)
	service = PomodoroService(timer)

	@app.get("/")
	def index():
		return render_template("index.html")

	@app.get("/api/timer/state")
	def get_state():
		return jsonify(service.get_timer_state())

	@app.post("/api/timer/start")
	def start_timer():
		return jsonify(service.start_timer())

	@app.post("/api/timer/pause")
	def pause_timer():
		return jsonify(service.pause_timer())

	@app.put("/api/timer/reset")
	def reset_timer():
		return jsonify(service.reset_timer())

	@app.post("/api/timer/update")
	def update_timer():
		return jsonify(service.update())

	@app.get("/api/stats")
	def get_stats():
		return jsonify(service.get_stats())

	return app


app = create_app()


if __name__ == "__main__":
	app.run(debug=True)
