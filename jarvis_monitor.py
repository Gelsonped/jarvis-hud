import os
import shutil
import json
import datetime
import platform

def get_system_health():
    # Disk usage for C:
    try:
        total, used, free = shutil.disk_usage("C:/")
        disk_info = {
            "total_gb": round(total / (2**30), 2),
            "used_gb": round(used / (2**30), 2),
            "free_gb": round(free / (2**30), 2),
            "percent_free": round((free / total) * 100, 1)
        }
    except Exception as e:
        disk_info = {"error": str(e)}

    # System info
    sys_info = {
        "platform": platform.system(),
        "release": platform.release(),
        "node": platform.node(),
        "timestamp": datetime.datetime.now().isoformat()
    }

    report = {
        "system": sys_info,
        "disk": disk_info,
        "status": "HEALTHY" if disk_info.get("percent_free", 0) > 10 else "WARNING_LOW_DISK"
    }
    return report

if __name__ == "__main__":
    report = get_system_health()
    report_path = os.path.join(os.path.dirname(__file__), "system_health.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=4, ensure_ascii=False)
    print(f"Jarvis System Health Report generated at: {report_path}")
    print(json.dumps(report, indent=4, ensure_ascii=False))
