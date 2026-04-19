"""
MedRisk AI — Alert Utility Functions
Formatting and notification helpers for the alert system.
"""


def format_alert_banner(alert: dict) -> str:
    """Format an alert for display as a banner notification."""
    severity_emoji = {"Critical": "🚨", "Warning": "⚠️"}
    emoji = severity_emoji.get(alert.get("severity", ""), "ℹ️")
    
    patient_name = alert.get("patient_name", "Unknown Patient")
    reason = alert.get("trigger_reason", "Emergency condition detected")
    
    return f"{emoji} **EMERGENCY ALERT** — {patient_name}: {reason}"


def format_alert_sound_html() -> str:
    """Generate HTML/JS for browser sound notification."""
    return """
    <script>
    (function() {
        try {
            const AudioContext = window.AudioContext || window.webkitAudioContext;
            const ctx = new AudioContext();
            
            function playAlert() {
                const osc = ctx.createOscillator();
                const gain = ctx.createGain();
                osc.connect(gain);
                gain.connect(ctx.destination);
                
                osc.frequency.setValueAtTime(880, ctx.currentTime);
                osc.frequency.setValueAtTime(660, ctx.currentTime + 0.15);
                osc.frequency.setValueAtTime(880, ctx.currentTime + 0.3);
                
                gain.gain.setValueAtTime(0.3, ctx.currentTime);
                gain.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.5);
                
                osc.start(ctx.currentTime);
                osc.stop(ctx.currentTime + 0.5);
            }
            
            playAlert();
        } catch(e) {
            console.log('Audio alert not supported');
        }
    })();
    </script>
    """


def format_vital_status(vital_name: str, value, thresholds: dict) -> dict:
    """
    Return status info for a vital sign value.
    Returns dict with 'status' (normal/warning/critical), 'color', 'message'
    """
    status_map = {
        "heart_rate": {
            "critical_high": (135, "Dangerously high"),
            "critical_low": (40, "Critically low"),
            "warning_high": (100, "Elevated"),
            "warning_low": (55, "Low"),
            "unit": "bpm",
        },
        "spo2": {
            "critical_low": (88, "Critically low"),
            "warning_low": (92, "Below normal"),
            "unit": "%",
        },
        "blood_pressure_sys": {
            "critical_high": (190, "Hypertensive crisis"),
            "critical_low": (80, "Critically low"),
            "warning_high": (140, "Elevated"),
            "warning_low": (90, "Low"),
            "unit": "mmHg",
        },
        "temperature": {
            "critical_high": (40.0, "Hyperthermia"),
            "critical_low": (35.0, "Hypothermia"),
            "warning_high": (38.5, "Fever"),
            "unit": "°C",
        },
        "respiratory_rate": {
            "critical_high": (30, "Tachypnea"),
            "critical_low": (8, "Bradypnea"),
            "warning_high": (22, "Elevated"),
            "warning_low": (10, "Low"),
            "unit": "/min",
        },
    }

    info = status_map.get(vital_name, {})
    if not info or value is None:
        return {"status": "normal", "color": "#4CAF50", "message": ""}

    try:
        value = float(value)
    except (ValueError, TypeError):
        return {"status": "unknown", "color": "#9E9E9E", "message": "Invalid value"}

    # Check critical
    if "critical_high" in info and value > info["critical_high"][0]:
        return {"status": "critical", "color": "#F44336", "message": info["critical_high"][1]}
    if "critical_low" in info and value < info["critical_low"][0]:
        return {"status": "critical", "color": "#F44336", "message": info["critical_low"][1]}

    # Check warning
    if "warning_high" in info and value > info["warning_high"][0]:
        return {"status": "warning", "color": "#FF9800", "message": info["warning_high"][1]}
    if "warning_low" in info and value < info["warning_low"][0]:
        return {"status": "warning", "color": "#FF9800", "message": info["warning_low"][1]}

    return {"status": "normal", "color": "#4CAF50", "message": "Normal"}
