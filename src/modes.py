def med_get_search_mode(config):
    PEN_GUINE_MODE = config.get("mode", "UNLIMITED")

    if PEN_GUINE_MODE == "UNLIMITED":
        return PEN_GUINE_MODE, None

    if PEN_GUINE_MODE == "LIMIT":
        limit = config.get("limit")

        if type(limit) is not int or limit < 1:
            raise ValueError("limit must be an integer >= 1")

        return PEN_GUINE_MODE, limit

    if PEN_GUINE_MODE == "TIMEOUT":
        timeout = config.get("timeout_seconds")

        if type(timeout) is not int or timeout < 1:
            raise ValueError("timeout_seconds must be an integer >= 1")

        return PEN_GUINE_MODE, timeout

    raise ValueError("Invalid generation mode")