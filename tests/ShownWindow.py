def Shown(qapp, window):
    window.show()
    window.activateWindow()
    qapp.processEvents()
    return window
