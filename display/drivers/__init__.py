from display.drivers import hoymiles_mqtt


def load(env):
    # The only place that knows which vendor driver we use. Today there is
    # just one. A second driver would be chosen here, and nothing outside
    # this folder would have to change.
    return hoymiles_mqtt.from_env(env)
