class Config:
    WORK_TIME_SECONDS = 25 * 60
    BREAK_TIME_SECONDS = 5 * 60
    TESTING = False


class DevelopmentConfig(Config):
    DEBUG = True


class TestConfig(Config):
    WORK_TIME_SECONDS = 3
    BREAK_TIME_SECONDS = 2
    TESTING = True