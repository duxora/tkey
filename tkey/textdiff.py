def edit(shown, wanted):
    same = 0
    while same < min(len(shown), len(wanted)) and shown[same] == wanted[same]:
        same += 1
    return len(shown) - same, wanted[same:]
