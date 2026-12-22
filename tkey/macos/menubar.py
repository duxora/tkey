from . import tap


def title(enabled):
    return "VN" if enabled else "EN"


def run(session):
    import rumps

    app = rumps.App("tkey", title=title(session.enabled))

    def toggle(sender):
        session.toggle()

    def refresh(sender):
        app.title = title(session.enabled)

    app.menu = [rumps.MenuItem("Toggle Vietnamese", callback=toggle)]
    timer = rumps.Timer(callback=refresh, interval=0.5)
    event_tap = tap.install(session)
    timer.start()
    app.run()
