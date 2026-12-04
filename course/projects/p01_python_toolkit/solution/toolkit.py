"""Project 1, part A: reference solution. Try the tasks yourself before reading this!"""


def battery_runtime_hours(capacity_mah, draw_ma, reserve=0.0):
    usable_mah = capacity_mah * (1 - reserve)
    return usable_mah / draw_ma


def format_duration(hours):
    total_minutes = round(hours * 60)
    return f"{total_minutes // 60} h {total_minutes % 60} min"


def speed_command(distance):
    if distance <= 0 or distance < 0.3:
        return "stop"
    if distance < 1.0:
        return "slow"
    return "cruise"


def count_close(readings, threshold):
    count = 0
    for r in readings:
        if 0 < r < threshold:
            count += 1
    return count


def moving_average(values, window):
    if window < 1:
        raise ValueError("window must be at least 1")
    out = []
    for i in range(len(values) - window + 1):
        chunk = values[i:i + window]
        out.append(sum(chunk) / window)
    return out


def closest_obstacle(scan):
    best = None
    for i, d in enumerate(scan):
        if d > 0 and (best is None or d < best[1]):
            best = (i, d)
    return best


def summarize(readings):
    valid = [r for r in readings if r > 0]
    if not valid:
        return {"count": 0, "min": None, "max": None, "mean": None}
    return {"count": len(valid), "min": min(valid), "max": max(valid), "mean": sum(valid) / len(valid)}
