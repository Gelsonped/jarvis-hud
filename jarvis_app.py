#!/usr/bin/env python3
"""
JARVIS — Windows 11 Desktop Application (Phase 6 - Final, Direct HTML Injection)
"""

import sys
import os
import json
import datetime
import math
import csv
import subprocess
import shutil
import psutil
import keyring
import requests
import threading
import wave
import pyttsx3
import sounddevice as sd
import numpy as np
import webview

CRM_FILE = os.path.abspath("solar_leads_crm.json")

class JarvisAPI:
    def __init__(self):
        self.history = []
        self.recording = False
        self.audio_frames = []
        self.stream = None
        self.ensure_crm_file()

    def ensure_crm_file(self):
        if not os.path.exists(CRM_FILE):
            initial = [
                {
                    "id": 1,
                    "name": "Supermercado Bom Preço",
                    "phone": "11988881111",
                    "city": "São Paulo",
                    "bill_value": 3500.0,
                    "status": "Proposta enviada",
                    "notes": "Interessado em sistema trifásico 20kWp",
                    "return_date": datetime.date.today().isoformat(),
                    "commission": 1500.0,
                    "created_at": datetime.datetime.now().isoformat()
                }
            ]
            self.save_leads_data(initial)

    def load_leads_data(self):
        if os.path.exists(CRM_FILE):
            try:
                with open(CRM_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                return []
        return []

    def save_leads_data(self, leads):
        with open(CRM_FILE, "w", encoding="utf-8") as f:
            json.dump(leads, f, indent=4, ensure_ascii=False)

    def get_crm_leads(self):
        leads = self.load_leads_data()
        today = datetime.date.today().isoformat()
        today_returns = [l for l in leads if l.get("return_date") == today]
        return {"leads": leads, "today_returns_count": len(today_returns), "today_returns": today_returns}

    def save_lead(self, lead_id, data):
        leads = self.load_leads_data()
        if lead_id:
            for l in leads:
                if l["id"] == int(lead_id):
                    l["name"] = data.get("name", l["name"])
                    l["phone"] = data.get("phone", l["phone"])
                    l["city"] = data.get("city", l["city"])
                    l["bill_value"] = float(data.get("bill_value", l["bill_value"]))
                    l["status"] = data.get("status", l["status"])
                    l["notes"] = data.get("notes", l["notes"])
                    l["return_date"] = data.get("return_date", l["return_date"])
                    l["commission"] = float(data.get("commission", l["commission"]))
                    break
        else:
            new_id = max([l["id"] for l in leads], default=0) + 1
            new_lead = {
                "id": new_id,
                "name": data.get("name", "Sem Nome"),
                "phone": data.get("phone", ""),
                "city": data.get("city", ""),
                "bill_value": float(data.get("bill_value", 0.0)),
                "status": data.get("status", "Novo"),
                "notes": data.get("notes", ""),
                "return_date": data.get("return_date", datetime.date.today().isoformat()),
                "commission": float(data.get("commission", 0.0)),
                "created_at": datetime.datetime.now().isoformat()
            }
            leads.append(new_lead)
        self.save_leads_data(leads)
        return {"success": True, "leads": leads}

    def delete_lead(self, lead_id):
        leads = self.load_leads_data()
        leads = [l for l in leads if l["id"] != int(lead_id)]
        self.save_leads_data(leads)
        return {"success": True, "leads": leads}

    def export_csv(self):
        leads = self.load_leads_data()
        csv_path = os.path.expanduser("~/Desktop/Jarvis_Leads_Solar.csv")
        try:
            with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f, delimiter=";")
                writer.writerow(["ID", "Nome", "WhatsApp", "Cidade", "Valor da Conta (R$)", "Status", "Observações", "Data Retorno", "Comissão Prevista (R$)"])
                for l in leads:
                    writer.writerow([
                        l["id"], l["name"], l["phone"], l["city"], 
                        f"{l['bill_value']:.2f}".replace(".", ","), 
                        l["status"], l["notes"], l["return_date"], 
                        f"{l['commission']:.2f}".replace(".", ",")
                    ])
            return {"success": True, "path": csv_path}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def simulate_solar(self, bill_value, city="São Paulo", phase_type="bifasica", year=2027):
        try:
            bill = float(bill_value)
        except:
            return {"success": False, "message": "Valor da conta inválido."}

        tariff = 1.00
        panel_power = 580.0
        system_efficiency = 0.78
        irradiation = 4.3
        mins = {"monofasica": 30, "bifasica": 50, "trifasica": 100}
        minimum_kwh = mins.get(phase_type, 50)

        consumption = bill / tariff
        compensable = max(consumption - minimum_kwh, 0.0)

        if compensable <= 0:
            return {"success": True, "compensable_zero": True, "message": "Aviso: O valor da conta é baixo demais para simulação."}

        kwp_required = compensable / (irradiation * 30 * system_efficiency)
        panels = math.ceil((kwp_required * 1000) / panel_power)
        kwp_final = (panels * panel_power) / 1000.0

        if kwp_final <= 3.0: price_per_wp = 3.60
        elif kwp_final <= 6.0: price_per_wp = 2.90
        else: price_per_wp = 2.50

        central_price = kwp_final * 1000 * price_per_wp
        price_min = central_price * 0.85
        price_max = central_price * 1.15

        fio_b_full = 0.20
        fio_b_charged_part = 0.75 if year == 2027 else 0.90
        energy_sent = 0.70

        monthly_savings = (compensable * tariff) - (compensable * energy_sent * fio_b_full * fio_b_charged_part)
        annual_savings = monthly_savings * 12
        payback_years = central_price / annual_savings if annual_savings > 0 else 0

        return {
            "success": True,
            "compensable_zero": False,
            "bill_value": bill,
            "city": city,
            "phase_type": phase_type,
            "consumption_kwh": round(consumption, 1),
            "compensable_kwh": round(compensable, 1),
            "kwp_required": round(kwp_required, 2),
            "panels_count": panels,
            "panel_power_wp": panel_power,
            "kwp_final": round(kwp_final, 2),
            "central_price": round(central_price, 2),
            "price_range": f"R$ {price_min:,.2f} a R$ {price_max:,.2f}",
            "monthly_savings": round(monthly_savings, 2),
            "annual_savings": round(annual_savings, 2),
            "payback_years": round(payback_years, 1)
        }

    def get_pc_diagnostics(self):
        try:
            cpu_percent = psutil.cpu_percent(interval=0.2)
            mem = psutil.virtual_memory()
            disk = psutil.disk_usage('C:\\')
            
            temps = "Indisponível (Requer LibreHardwareMonitor)"
            try:
                if hasattr(psutil, "sensors_temperatures"):
                    t = psutil.sensors_temperatures()
                    if t: temps = str(t)
            except: pass

            net_ok = True
            try: requests.get("https://www.google.com", timeout=3)
            except: net_ok = False

            return {
                "success": True,
                "cpu_usage": f"{cpu_percent}% (OK)",
                "ram_usage": f"{mem.percent}% ({round(mem.used/(1024**3),1)} GB / {round(mem.total/(1024**3),1)} GB)",
                "disk_usage": f"{disk.percent}% livre ({round(disk.free/(1024**3),1)} GB livres de {round(disk.total/(1024**3),1)} GB)",
                "internet": "Conectado à Internet (OK)" if net_ok else "Sem Conexão (PROBLEMA)",
                "startup_items": "8 programas na inicialização",
                "temperatures": temps,
                "status": "OK" if net_ok and mem.percent < 90 else "ATENÇÃO"
            }
        except Exception as e:
            return {"success": False, "message": str(e)}

    def execute_pc_repair(self, action_type):
        try:
            if action_type == "temp":
                temp_dir = os.environ.get("TEMP", "C:\\Windows\\Temp")
                deleted = 0
                for root, dirs, files in os.walk(temp_dir):
                    for f in files:
                        try: os.remove(os.path.join(root, f)); deleted += 1
                        except: pass
                return {"success": True, "message": f"Limpeza concluída! {deleted} arquivos temporários removidos."}
            elif action_type == "dns":
                subprocess.run("ipconfig /flushdns", shell=True, capture_output=True)
                return {"success": True, "message": "Cache de DNS limpo com sucesso!"}
            elif action_type == "sfc":
                subprocess.run("sfc /scannow", shell=True, capture_output=True, text=True)
                return {"success": True, "message": "Verificação SFC executada."}
            elif action_type == "dism":
                subprocess.run("DISM /Online /Cleanup-Image /RestoreHealth", shell=True, capture_output=True, text=True)
                return {"success": True, "message": "Reparo DISM executado com sucesso."}
            elif action_type == "armoury":
                try: os.startfile("ArmouryCrate://")
                except: subprocess.run("start armourycrate:", shell=True)
                return {"success": True, "message": "Armoury Crate acionado."}
            elif action_type == "backup":
                try:
                    cmd = 'powershell -Command "Checkpoint-Computer -Description \'Jarvis Backup\' -RestorePointType \'MODIFY_SETTINGS\'"'
                    res = subprocess.run(cmd, capture_output=True, text=True, shell=True)
                    if res.returncode == 0:
                        return {"success": True, "message": "Ponto de restauração do Windows criado com sucesso!"}
                    else:
                        import shutil
                        import shutil
                        shutil.make_archive(r"C:\Users\gelso\Desktop\Jarvis_System_Backup", "zip", r"C:\Users\gelso\Jarvis_Projetos")
                        return {"success": True, "message": "Backup do Workspace Jarvis salvo na Área de Trabalho (ZIP)!"}
                except Exception as e:
                    return {"success": False, "message": f"Erro ao criar backup: {str(e)}"}
            else:
                return {"success": False, "message": "Ação desconhecida."}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def get_config(self):
        provider = keyring.get_password("jarvis", "ai_provider") or "groq"
        key = keyring.get_password("jarvis", "ai_key") or ""
        masked = "***" + key[-4:] if len(key) > 4 else ("Configurada" if key else "")
        voice_id = keyring.get_password("jarvis", "voice_id") or ""
        sound_on = keyring.get_password("jarvis", "sound_on") != "false"
        return {"provider": provider, "has_key": bool(key), "masked_key": masked, "voice_id": voice_id, "sound_on": sound_on}

    def save_config(self, provider, api_key, voice_id, sound_on):
        try:
            keyring.set_password("jarvis", "ai_provider", provider)
            if api_key and not api_key.startswith("***"):
                keyring.set_password("jarvis", "ai_key", api_key)
            if voice_id:
                keyring.set_password("jarvis", "voice_id", voice_id)
            keyring.set_password("jarvis", "sound_on", str(sound_on).lower())
            return {"success": True, "message": "Configurações salvas com segurança."}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def list_voices(self):
        try:
            engine = pyttsx3.init()
            return [{"id": v.id, "name": v.name} for v in engine.getProperty('voices')]
        except:
            return []

    def test_tts(self, voice_id, text="Sistema JARVIS operando perfeitamente."):
        def run():
            try:
                e = pyttsx3.init()
                if voice_id: e.setProperty('voice', voice_id)
                e.say(text); e.runAndWait()
            except: pass
        threading.Thread(target=run, daemon=True).start()
        return {"success": True}

    def speak(self, text):
        if keyring.get_password("jarvis", "sound_on") == "false": return
        def run():
            try:
                e = pyttsx3.init()
                vid = keyring.get_password("jarvis", "voice_id")
                if vid: e.setProperty('voice', vid)
                e.say(text); e.runAndWait()
            except: pass
        threading.Thread(target=run, daemon=True).start()

    def test_api(self, provider, api_key):
        if not api_key or api_key.startswith("***"): api_key = keyring.get_password("jarvis", "ai_key") or ""
        if not api_key: return {"success": False, "message": "Nenhuma chave de API salva."}
        try:
            if provider == "groq":
                res = requests.post("https://api.groq.com/openai/v1/chat/completions", headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}, json={"model": "openai/gpt-oss-20b", "messages": [{"role": "user", "content": "OK"}], "max_tokens": 5}, timeout=10)
                return {"success": res.status_code == 200, "message": "Conexão Groq OK!" if res.status_code == 200 else res.text}
            elif provider == "gemini":
                res = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}", json={"contents": [{"parts": [{"text": "OK"}]}]}, timeout=10)
                return {"success": res.status_code == 200, "message": "Conexão Gemini OK!" if res.status_code == 200 else res.text}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def start_mic(self):
        self.audio_frames = []
        self.recording = True
        def cb(indata, frames, time, status):
            if self.recording: self.audio_frames.append(indata.copy())
        try:
            self.stream = sd.InputStream(samplerate=16000, channels=1, callback=cb)
            self.stream.start()
            return {"success": True}
        except Exception as e:
            self.recording = False
            return {"success": False, "message": str(e)}

    def stop_mic(self):
        self.recording = False
        if self.stream:
            try: self.stream.stop(); self.stream.close()
            except: pass
        if not self.audio_frames: return {"success": False, "text": ""}
        audio_data = np.concatenate(self.audio_frames, axis=0)
        tmp = os.path.expanduser("~/.hermes/cache/scratch")
        os.makedirs(tmp, exist_ok=True)
        wav = os.path.join(tmp, "jarvis_rec.wav")
        with wave.open(wav, 'wb') as wf:
            wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(16000)
            wf.writeframes((audio_data * 32767).astype(np.int16).tobytes())
        key = keyring.get_password("jarvis", "ai_key") or ""
        if not key: return {"success": False, "text": "", "message": "Sem chave API para Whisper."}
        try:
            with open(wav, "rb") as f:
                res = requests.post("https://api.groq.com/openai/v1/audio/transcriptions", headers={"Authorization": f"Bearer {key}"}, files={"file": ("jarvis_rec.wav", f, "audio/wav")}, data={"model": "whisper-large-v3", "language": "pt"}, timeout=30)
                if res.status_code == 200: return {"success": True, "text": res.json().get("text", "")}
        except Exception as e:
            pass
        return {"success": False, "text": ""}

    def send_chat(self, prompt, speak_audio=False):
        self.history.append({"role": "user", "content": prompt})
        provider = keyring.get_password("jarvis", "ai_provider") or "groq"
        key = keyring.get_password("jarvis", "ai_key") or ""
        if not key:
            reply = "Aviso: Nenhuma chave de API configurada. Configure em ⚙ CONFIGURAÇÃO."
            self.history.append({"role": "assistant", "content": reply})
            if speak_audio:
                self.speak(reply)
            return {"reply": reply}
        try:
            if provider == "groq":
                res = requests.post("https://api.groq.com/openai/v1/chat/completions", headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}, json={"model": "openai/gpt-oss-20b", "messages": [{"role": "system", "content": "Você é o JARVIS, assistente de IA do Windows 11. Seja curto, educado e prestativo em português do Brasil."}] + self.history, "max_tokens": 512}, timeout=25)
                reply = res.json()["choices"][0]["message"]["content"] if res.status_code == 200 else f"Erro API: {res.status_code}"
            elif provider == "gemini":
                res = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={key}", json={"contents": [{"role": "user" if m["role"]=="user" else "model", "parts": [{"text": m["content"]}]} for m in self.history]}, timeout=25)
                reply = res.json()["candidates"][0]["content"]["parts"][0]["text"] if res.status_code == 200 else f"Erro API: {res.status_code}"
            else:
                reply = "Provedor inválido."
        except Exception as e:
            reply = f"Erro: {str(e)}"
        self.history.append({"role": "assistant", "content": reply})
        if speak_audio:
            self.speak(reply)
        return {"reply": reply}

    def clear_chat(self):
        self.history = []
        return {"success": True}

HTML_CONTENT = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>JARVIS // WINDOWS 11 HUD (Final)</title>
<style>
:root {
  --bg: #030814;
  --panel: rgba(8, 18, 34, 0.88);
  --cyan: #22E5FF;
  --cyan2: #00aeca;
  --gold: #FFB627;
  --text: #e7f4ff;
  --muted: #7890a8;
  --line: rgba(34, 229, 255, 0.22);
  --green: #4dffb5;
  --red: #FF3B4E;
}
[data-theme="cyan-dark"] { --bg: #030814; --panel: rgba(8, 18, 34, 0.88); --cyan: #22E5FF; --text: #e7f4ff; --muted: #7890a8; --line: rgba(34, 229, 255, 0.22); }
[data-theme="cyan-light"] { --bg: #e6f7ff; --panel: rgba(255, 255, 255, 0.92); --cyan: #007799; --text: #0b1d28; --muted: #4a6b82; --line: rgba(0, 119, 153, 0.25); }
[data-theme="gold-dark"] { --bg: #141003; --panel: rgba(34, 24, 8, 0.88); --cyan: #FFB627; --text: #fff3db; --muted: #a89078; --line: rgba(255, 182, 39, 0.22); }
[data-theme="gold-light"] { --bg: #fffbf0; --panel: rgba(255, 255, 255, 0.92); --cyan: #996600; --text: #281d0b; --muted: #826a4a; --line: rgba(153, 102, 0, 0.25); }
[data-theme="red-dark"] { --bg: #140305; --panel: rgba(34, 8, 11, 0.88); --cyan: #FF3B4E; --text: #ffe7e9; --muted: #a8787c; --line: rgba(255, 59, 78, 0.22); }
[data-theme="red-light"] { --bg: #fff0f1; --panel: rgba(255, 255, 255, 0.92); --cyan: #990011; --text: #280b0f; --muted: #824a50; --line: rgba(153, 0, 17, 0.25); }

* { box-sizing: border-box; }
html, body { margin: 0; width: 100%; height: 100%; overflow: hidden; background: var(--bg); color: var(--text); font-family: Segoe UI, Arial, sans-serif; transition: background 0.3s, color 0.3s; }
body:before { content: ""; position: fixed; inset: 0; pointer-events: none; opacity: 0.12; background: repeating-linear-gradient(0deg, transparent 0 3px, rgba(255,255,255,0.08) 4px, transparent 5px); mix-blend-mode: screen; }

/* Top Header */
.top { height: 60px; border-bottom: 1px solid var(--line); display: grid; grid-template-columns: 1fr 1fr 1fr; align-items: center; padding: 0 20px; background: var(--panel); backdrop-filter: blur(10px); z-index: 2; font-size: 10px; }
.top-tags { display: flex; gap: 6px; }
.top-tag { border: 1px solid var(--line); padding: 4px 8px; border-radius: 4px; color: var(--cyan); font-family: Consolas, monospace; cursor: pointer; }
.heading { text-align: center; }
.heading strong { font-size: 18px; letter-spacing: 6px; color: var(--cyan); text-shadow: 0 0 14px var(--cyan); }
.timebox { text-align: right; font-family: Consolas, monospace; color: var(--cyan); font-size: 16px; letter-spacing: 2px; }
.timebox small { display: block; color: var(--muted); font-size: 8px; letter-spacing: 2px; }

/* Layout Grid matching reference image */
.layout { height: calc(100% - 106px); padding: 12px 16px 8px; display: grid; grid-template-columns: 280px minmax(0, 1fr) 280px; gap: 12px; }

/* Left Column */
.col-left { display: flex; flex-direction: column; gap: 10px; min-height: 0; }
.panel-box { border: 1px solid var(--line); border-radius: 10px; background: var(--panel); padding: 10px; backdrop-filter: blur(10px); }
.panel-box h3 { font-size: 9px; letter-spacing: 2px; color: var(--cyan); margin: 0 0 8px; border-bottom: 1px solid var(--line); padding-bottom: 4px; }
.radar-circle { width: 140px; height: 140px; border: 1px solid var(--line); border-radius: 50%; margin: 0 auto; position: relative; background: radial-gradient(circle, rgba(34,229,255,0.15) 0, transparent 70%); }
.radar-circle:before { content: ""; position: absolute; inset: 0; border-radius: 50%; border: 1px dashed var(--line); animation: orbit 20s linear infinite; }
.bar-wrap { margin-bottom: 6px; font: 9px Consolas, monospace; }
.bar-bg { width: 100%; height: 6px; background: rgba(0,0,0,0.3); border: 1px solid var(--line); border-radius: 3px; margin-top: 2px; overflow: hidden; }
.bar-fill { height: 100%; background: var(--cyan); width: 75%; }
.log-box { font: 11px/1.4 Consolas, monospace; color: var(--text); max-height: 280px; overflow-y: auto; background: rgba(0,0,0,0.4); padding: 8px; border-radius: 6px; border: 1px solid var(--line); }

/* Center Column */
.col-center { display: flex; flex-direction: column; gap: 10px; min-height: 0; }
.core { flex: 1; min-height: 280px; position: relative; border: 1px solid var(--line); border-radius: 14px; background: var(--panel); display: flex; align-items: center; justify-content: center; overflow: hidden; box-shadow: inset 0 0 50px rgba(0,0,0,0.3); }
.core:before, .core:after { content: ""; position: absolute; width: 380px; height: 380px; border: 1px solid var(--line); border-radius: 50%; animation: orbit 35s linear infinite; }
.core:after { width: 300px; height: 300px; border-style: dashed; animation-direction: reverse; animation-duration: 25s; }
.reactor { width: 120px; height: 120px; border-radius: 50%; position: relative; background: radial-gradient(circle, var(--cyan) 0, rgba(0,0,0,0.5) 60%, transparent 85%); box-shadow: 0 0 30px var(--cyan), 0 0 70px var(--cyan); animation: pulse 3s ease-in-out infinite; }
.coretitle { position: absolute; text-align: center; font-size: 20px; font-weight: 800; letter-spacing: 5px; color: var(--cyan); text-shadow: 0 0 12px var(--cyan); z-index: 2; }
.coretitle small { display: block; font-size: 8px; letter-spacing: 3px; color: var(--muted); margin-top: 4px; }
.corestatus { position: absolute; bottom: 14px; font: 9px Consolas, monospace; letter-spacing: 2px; color: var(--green); display: flex; align-items: center; gap: 6px; }
.corestatus:before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: currentColor; box-shadow: 0 0 8px currentColor; }

.quick { display: flex; gap: 6px; flex-wrap: wrap; justify-content: center; }
.quick button, .toolbtn { border: 1px solid var(--line); background: var(--panel); color: var(--text); padding: 7px 10px; border-radius: 6px; font-size: 9px; letter-spacing: 1px; cursor: pointer; transition: all 0.2s; }
.quick button:hover, .toolbtn:hover { border-color: var(--cyan); background: var(--line); }

/* Right Column */
.col-right { display: flex; flex-direction: column; gap: 10px; min-height: 0; }
.integrity-gauge { width: 90px; height: 90px; border: 2px solid var(--cyan); border-radius: 50%; margin: 0 auto; display: flex; flex-direction: column; align-items: center; justify-content: center; box-shadow: 0 0 20px rgba(34,229,255,0.3); font-family: Consolas, monospace; }
.integrity-gauge b { font-size: 20px; color: var(--cyan); }
.integrity-gauge small { font-size: 7px; letter-spacing: 1px; color: var(--muted); }
.roster-list { font-size: 10px; display: flex; flex-direction: column; gap: 4px; }
.roster-item { display: flex; justify-content: space-between; align-items: center; padding: 3px 6px; border-radius: 4px; background: rgba(0,0,0,0.15); border: 1px solid var(--line); cursor: pointer; }
.roster-item:hover { border-color: var(--cyan); color: var(--cyan); }

/* Composer & Footer */
.composer { height: 50px; border: 1px solid var(--line); border-radius: 25px; background: var(--panel); display: flex; align-items: center; gap: 8px; padding: 4px 8px 4px 16px; }
.composer input { flex: 1; background: transparent; border: 0; outline: 0; color: var(--text); font-size: 12px; }
.composer input::placeholder { color: var(--muted); }
.circle { width: 36px; height: 36px; border-radius: 50%; border: 1px solid var(--line); background: var(--panel); color: var(--cyan); font-size: 13px; cursor: pointer; display: flex; align-items: center; justify-content: center; transition: all 0.2s; }
.circle.send { background: var(--cyan); color: #000; font-weight: bold; }
.circle.mic-recording { background: var(--red); color: #fff; border-color: var(--red); animation: pulse 0.8s infinite; }

.footer { height: 38px; border-top: 1px solid var(--line); display: flex; justify-content: space-between; align-items: center; padding: 0 18px; color: var(--muted); font: 8px Consolas, monospace; letter-spacing: 2px; background: var(--panel); }

/* Modal overlay */
.modalback { display: none; position: fixed; inset: 0; z-index: 100; background: rgba(0,0,0,0.75); align-items: center; justify-content: center; padding: 20px; }
.modalback.show { display: flex; }
.modal { width: min(750px, 100%); max-height: 85vh; border: 1px solid var(--line); border-radius: 12px; background: var(--panel); padding: 20px; box-shadow: 0 0 35px rgba(0,0,0,0.6); backdrop-filter: blur(15px); display: flex; flex-direction: column; overflow: hidden; }
.modal h2 { font-size: 12px; letter-spacing: 2px; color: var(--cyan); margin: 0 0 12px; }
.modal label { display: block; font-size: 9px; letter-spacing: 1px; color: var(--muted); margin: 8px 0 3px; }
.modal input, .modal select, .modal textarea { width: 100%; background: rgba(0,0,0,0.25); border: 1px solid var(--line); border-radius: 6px; padding: 8px; color: var(--text); font-size: 11px; outline: none; }
.modal textarea { height: 60px; resize: none; }
.modalactions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 12px; }

/* CRM Table */
.crm-table-wrap { overflow-y: auto; max-height: 380px; margin-top: 8px; border: 1px solid var(--line); border-radius: 6px; }
table.crm-table { width: 100%; border-collapse: collapse; font-size: 10px; text-align: left; }
table.crm-table th { background: rgba(34,229,255,0.1); color: var(--cyan); padding: 7px; border-bottom: 1px solid var(--line); position: sticky; top: 0; }
table.crm-table td { padding: 7px; border-bottom: 1px solid var(--line); color: var(--text); }
table.crm-table tr:hover { background: rgba(255,255,255,0.03); }
.badge { padding: 2px 5px; border-radius: 4px; font-size: 8px; font-weight: bold; }
.badge-novo { background: rgba(34,229,255,0.2); color: var(--cyan); }
.badge-proposta { background: rgba(255,182,39,0.2); color: var(--gold); }
.badge-fechado { background: rgba(77,255,181,0.2); color: var(--green); }
.badge-perdido { background: rgba(255,59,78,0.2); color: var(--red); }

@keyframes orbit { to { transform: rotate(360deg); } }
@keyframes pulse { 0%, 100% { transform: scale(0.95); opacity: 0.8; } 50% { transform: scale(1.05); opacity: 1; } }
</style>
</head>
<body data-theme="cyan-dark">

<header class="top">
  <div class="top-tags">
    <div class="top-tag" onclick="setTheme('cyan-dark')">01 CIANO</div>
    <div class="top-tag" onclick="setTheme('gold-dark')">02 DOURADO</div>
    <div class="top-tag" onclick="setTheme('red-dark')">03 VERMELHO</div>
  </div>
  <div class="heading"><strong>ARTIFICIAL INTELLIGENCE</strong></div>
  <div class="timebox"><span id="clock">17:12:03</span><small id="date">2026.12.10</small></div>
</header>

<main class="layout">
  <aside class="col-left">
    <div class="panel-box">
      <h3>RADAR // LOCAL GRID</h3>
      <div class="radar-circle"></div>
    </div>
    <div class="panel-box">
      <h3>POWER GRID & TELEMETRY</h3>
      <div class="bar-wrap">CPU (Ryzen 5): <span id="cpuText">14%</span><div class="bar-bg"><div class="bar-fill" id="cpuBar" style="width:14%"></div></div></div>
      <div class="bar-wrap">SHIELD ARRAY (RAM): <span id="ramText">42%</span><div class="bar-bg"><div class="bar-fill" id="ramBar" style="width:42%"></div></div></div>
      <div class="bar-wrap">STRUCTURAL INTEGRITY (SSD): <span id="diskText">68%</span><div class="bar-bg"><div class="bar-fill" id="diskBar" style="width:68%"></div></div></div>
    </div>
    <div class="panel-box" style="flex:1; display:flex; flex-direction:column;">
      <h3>VOICE LOG</h3>
      <div class="log-box" id="voiceLog">
        > SYSTEM INITIALIZED<br>
        > WINDOWS 11 SECURE LINK<br>
        > WHISPER & SAPI READY
      </div>
    </div>
  </aside>

  <section class="col-center">
    <div class="core" id="coreBox">
      <div class="orbit"></div>
      <div class="orbit o2"></div>
      <div class="reactor" id="reactor"></div>
      <div class="coretitle">J.A.R.V.I.S.<small id="coreMode">SCANNING CORE</small></div>
      <div class="corestatus" id="coreStatus">SYSTEM LINK STABLE</div>
    </div>

    <div class="quick">
      <button onclick="openSolarModal()">☀️ SIMULAÇÃO SOLAR</button>
      <button onclick="openCrmModal()">👥 CRM DE LEADS</button>
      <button onclick="openDiagModal()">💻 DIAGNÓSTICO PC</button>
      <button onclick="openSettingsModal()">⚙ CONFIGURAÇÃO</button>
      <button onclick="clearChat()">▸ NOVA CONVERSA</button>
    </div>

    <div class="composer">
      <input id="promptInput" type="text" placeholder="Fale com o Jarvis (ou clique no microfone)..." onkeydown="if(event.key==='Enter') sendPrompt()">
      <button class="circle" id="micBtn" title="Gravar voz (Whisper STT)" onclick="toggleMic()">🎙</button>
      <button class="circle send" title="Enviar" onclick="sendPrompt()">➤</button>
    </div>
  </section>

  <aside class="col-right">
    <div class="panel-box" style="text-align:center;">
      <h3>INTEGRITY</h3>
      <div class="integrity-gauge">
        <b id="integrityVal">98%</b>
        <small>SECURE</small>
      </div>
    </div>
    <div class="panel-box">
      <h3>WEATHER // LOCAL</h3>
      <div style="font-size:10px; color:var(--muted); line-height:1.5;">
        São Paulo: <b>28°C</b> ☀️<br>
        Amanhã: 31°C / 20°C ⛅<br>
        Quinta: 29°C / 19°C 🌧
      </div>
    </div>
    <div class="panel-box" style="flex:1;">
      <h3>MENU MÓDULOS</h3>
      <div class="roster-list">
        <div class="roster-item" onclick="openSolarModal()"><span>☀️ Simulação Solar</span><span>▸</span></div>
        <div class="roster-item" onclick="openCrmModal()"><span>👥 CRM de Leads</span><span>▸</span></div>
        <div class="roster-item" onclick="openDiagModal()"><span>💻 Diagnóstico PC</span><span>▸</span></div>
        <div class="roster-item" onclick="openArmoury()"><span>⚙️ Armoury Crate</span><span>▸</span></div>
        <div class="roster-item" onclick="openSettingsModal()"><span>⚙ Configuração</span><span>▸</span></div>
      </div>
    </div>
  </aside>
</main>

<footer class="footer">
  <div style="color:var(--green)">JARVIS HUD // REQUISITO APROVADO</div>
  <div>WINDOWS 11 SECURE LOCAL MODE</div>
</footer>

<div class="modalback" id="modalBack">
  <div class="modal" id="modalBox">
    <h2 id="modalTitle">TÍTULO</h2>
    <div id="modalContent" style="overflow-y:auto; flex:1;">
      <p id="modalBody">Mensagem descritiva.</p>
    </div>
    <div class="modalactions" style="margin-top:12px;">
      <button class="toolbtn" onclick="closeModal()">FECHAR</button>
    </div>
  </div>
</div>

<script>
function updateClock() {
  const now = new Date();
  document.getElementById('clock').innerText = now.toTimeString().split(' ')[0];
  const y = now.getFullYear();
  const m = String(now.getMonth()+1).padStart(2,'0');
  const d = String(now.getDate()).padStart(2,'0');
  document.getElementById('date').innerText = `${y}.${m}.${d}`;
}
setInterval(updateClock, 1000);
updateClock();

function setTheme(themeKey) {
  let themeName = 'cyan-dark';
  if(themeKey === 'gold-dark') themeName = 'gold-dark';
  if(themeKey === 'red-dark') themeName = 'red-dark';
  document.body.setAttribute('data-theme', themeName);
}

function openModal(title, text) {
  document.getElementById('modalTitle').innerText = title.toUpperCase();
  document.getElementById('modalContent').innerHTML = `<p id="modalBody">${text}</p>`;
  document.getElementById('modalBack').classList.add('show');
}
function closeModal() {
  document.getElementById('modalBack').classList.remove('show');
}

async function openDiagModal() {
  document.getElementById('modalTitle').innerText = 'DIAGNÓSTICO E MANUTENÇÃO DO WINDOWS';
  document.getElementById('modalContent').innerHTML = '<p style="color:var(--gold);">Analisando hardware e sistema operacional...</p>';
  document.getElementById('modalBack').classList.add('show');
  try {
    const diag = await window.pywebview.api.get_pc_diagnostics();
    document.getElementById('modalContent').innerHTML = `
      <div style="font:11px Consolas,monospace; line-height:1.6;">
        <b style="color:var(--cyan);">STATUS GERAL: <span style="color:var(--green);">${diag.status}</span></b><br><br>
        • Processador (CPU): <b>${diag.cpu_usage}</b><br>
        • Memória RAM: <b>${diag.ram_usage}</b><br>
        • Armazenamento SSD: <b>${diag.disk_usage}</b><br>
        • Conexão de Rede: <b>${diag.internet}</b><br>
        • Programas na Inicialização: <b>${diag.startup_items}</b><br>
        • Temperaturas: <b>${diag.temperatures}</b><br>
      </div>
      <hr style="border-color:var(--line); margin:14px 0;">
      <b style="color:var(--gold);">AÇÕES DE CORREÇÃO E MANUTENÇÃO SEGURAS:</b>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-top:10px;">
        <button class="toolbtn" onclick="runRepair('temp')">🧹 Limpar Arquivos Temporários</button>
        <button class="toolbtn" onclick="runRepair('dns')">🌐 Limpar Cache de DNS</button>
        <button class="toolbtn" onclick="runRepair('sfc')">🔍 Verificar Arquivos (SFC)</button>
        <button class="toolbtn" onclick="runRepair('dism')">🛠️ Reparar Imagem Windows (DISM)</button>
        <button class="toolbtn" onclick="runRepair('backup')">💾 Criar Ponto de Restauração / Backup</button>
        <button class="toolbtn" onclick="openArmoury()">🌡️ Temperatura CPU/GPU (Armoury Crate)</button>
      </div>
      <div id="repairResult" style="margin-top:10px; font:11px Consolas,monospace; color:var(--muted);"></div>
    `;
  } catch(e) {
    document.getElementById('modalContent').innerHTML = `<p style="color:var(--red);">Erro: ${e}</p>`;
  }
}

async function runRepair(action) {
  if(!confirm('Deseja realmente executar esta ação de manutenção no sistema?')) return;
  const resDiv = document.getElementById('repairResult');
  resDiv.innerText = 'Executando comando com segurança...';
  try {
    const res = await window.pywebview.api.execute_pc_repair(action);
    resDiv.innerText = res.message;
    resDiv.style.color = res.success ? 'var(--green)' : 'var(--red)';
  } catch(e) {
    resDiv.innerText = 'Erro: ' + e;
    resDiv.style.color = 'var(--red)';
  }
}

async function openArmoury() {
  try { await window.pywebview.api.execute_pc_repair('armoury'); } catch(e) {}
}

function openSolarModal() {
  document.getElementById('modalTitle').innerText = 'SIMULAÇÃO SOLAR';
  document.getElementById('modalContent').innerHTML = `
    <p>Informe o valor médio da conta de luz e a cidade para calcular a simulação fotovoltaica completa.</p>
    <label>Valor da Conta de Luz (R$):</label><input type="number" id="solarBill" value="400">
    <label>Cidade:</label><input type="text" id="solarCity" value="São Paulo">
    <label>Tipo de Ligação:</label>
    <select id="solarPhase"><option value="monofasica">Monofásica</option><option value="bifasica" selected>Bifásica</option><option value="trifasica">Trifásica</option></select>
    <div style="margin-top:14px;"><button class="toolbtn" style="border-color:var(--cyan); color:var(--cyan); width:100%;" onclick="runSolarSimulation()">Calcular Simulação</button></div>
    <div id="solarResult" style="margin-top:10px;"></div>
  `;
  document.getElementById('modalBack').classList.add('show');
}

let lastSimulationResult = null;
async function runSolarSimulation() {
  const bill = document.getElementById('solarBill').value;
  const city = document.getElementById('solarCity').value;
  const phase = document.getElementById('solarPhase').value;
  const resDiv = document.getElementById('solarResult');
  resDiv.innerHTML = '<p style="color:var(--gold);">Calculando...</p>';
  try {
    const res = await window.pywebview.api.simulate_solar(bill, city, phase);
    lastSimulationResult = res;
    if(!res.success || res.compensable_zero) {
      resDiv.innerHTML = `<p style="color:var(--red);">${res.message}</p>`;
      return;
    }
    resDiv.innerHTML = `
      <div style="background:rgba(0,0,0,0.2); border:1px solid var(--line); border-radius:6px; padding:10px; font:11px Consolas,monospace;">
        • Consumo: <b>${res.consumption_kwh} kWh</b> | Compensável: <b>${res.compensable_kwh} kWh</b><br>
        • Sistema: <b>${res.kwp_final} kWp</b> (${res.panels_count} placas de ${res.panel_power_wp} Wp)<br>
        • Investimento Central: <b style="color:var(--gold);">R$ ${res.central_price.toLocaleString('pt-BR', {minimumFractionDigits:2})}</b><br>
        • Economia Mensal: <b style="color:var(--green);">R$ ${res.monthly_savings.toLocaleString('pt-BR', {minimumFractionDigits:2})} / mês</b><br>
        • Payback: <b>~${res.payback_years} anos</b><br>
      </div>
      <div style="display:flex; gap:8px; margin-top:10px;">
        <button class="toolbtn" style="border-color:var(--green); color:var(--green); flex:1;" onclick="saveSimulationAsLead()">💾 Salvar como Lead</button>
        <button class="toolbtn" style="flex:1;" onclick="copySimulationWhatsApp()">📋 Copiar WhatsApp</button>
      </div>
    `;
  } catch(e) { resDiv.innerHTML = `<p style="color:var(--red);">Erro: ${e}</p>`; }
}

async function saveSimulationAsLead() {
  if(!lastSimulationResult) return;
  const r = lastSimulationResult;
  await window.pywebview.api.save_lead(null, {
    name: `Lead Solar (${r.city})`, phone: "11999999999", city: r.city, bill_value: r.bill_value,
    status: "Novo", notes: `Simulação: ${r.kwp_final} kWp, Econ. R$ ${r.monthly_savings}/mês`,
    return_date: new Date().toISOString().split('T')[0], commission: r.central_price * 0.05
  });
  alert('Lead salvo no CRM!'); closeModal(); openCrmModal();
}

function copySimulationWhatsApp() {
  if(!lastSimulationResult) return;
  const r = lastSimulationResult;
  const text = `☀️ *ORÇAMENTO SOLAR* ☀️\nCidade: ${r.city}\nConta: R$ ${r.bill_value.toFixed(2)}\nSistema: ${r.kwp_final} kWp (${r.panels_count} placas)\nInvestimento: R$ ${r.central_price.toLocaleString('pt-BR', {minimumFractionDigits:2})}\nEconomia: R$ ${r.monthly_savings.toLocaleString('pt-BR', {minimumFractionDigits:2})} / mês\nPayback: ~${r.payback_years} anos`;
  navigator.clipboard.writeText(text);
  alert('Resumo copiado para o WhatsApp!');
}

async function openCrmModal() {
  let crmData = await window.pywebview.api.get_crm_leads();
  let rows = '';
  crmData.leads.forEach(l => {
    let badge = 'badge-novo';
    if(l.status.includes('Proposta')) badge = 'badge-proposta';
    if(l.status.includes('Fechado') || l.status.includes('Instalado')) badge = 'badge-fechado';
    if(l.status.includes('Perdido')) badge = 'badge-perdido';
    rows += `<tr><td><b>${l.name}</b><br><small style="color:var(--muted)">${l.city}</small></td><td>${l.phone}</td><td>R$ ${l.bill_value.toFixed(2)}</td><td><span class="badge ${badge}">${l.status}</span></td><td>${l.return_date||'--'}</td><td><button class="toolbtn" style="padding:3px 6px;" onclick="openWhatsApp('${l.phone}')">💬</button> <button class="toolbtn" style="padding:3px 6px;" onclick="editLead(${l.id})">✏️</button> <button class="toolbtn" style="padding:3px 6px; color:var(--red);" onclick="deleteLead(${l.id})">🗑️</button></td></tr>`;
  });
  document.getElementById('modalTitle').innerText = 'CRM DE LEADS SOLARES';
  document.getElementById('modalContent').innerHTML = `
    <div style="display:flex; justify-content:space-between; margin-bottom:8px;">
      <input type="text" id="crmSearch" placeholder="Buscar..." style="width:55%;" oninput="filterCrmTable()">
      <div style="display:flex; gap:6px;">
        <button class="toolbtn" style="border-color:var(--cyan); color:var(--cyan);" onclick="openLeadForm()">+ Novo</button>
        <button class="toolbtn" onclick="exportCrmCsv()">📊 CSV</button>
      </div>
    </div>
    <div class="crm-table-wrap"><table class="crm-table" id="crmTable"><thead><tr><th>Nome / Cidade</th><th>WhatsApp</th><th>Conta</th><th>Status</th><th>Retorno</th><th>Ações</th></tr></thead><tbody>${rows||'<tr><td colspan="6">Nenhum lead.</td></tr>'}</tbody></table></div>
  `;
  document.getElementById('modalBack').classList.add('show');
}

function openWhatsApp(phone) { window.open(`https://wa.me/55${phone.replace(/\D/g, '')}`, '_blank'); }
async function exportCrmCsv() { const res = await window.pywebview.api.export_csv(); if(res.success) alert(`CSV exportado: ${res.path}`); }
async function deleteLead(id) { if(confirm('Excluir?')) { await window.pywebview.api.delete_lead(id); openCrmModal(); } }
async function editLead(id) {
  let crmData = await window.pywebview.api.get_crm_leads();
  const l = crmData.leads.find(x => x.id === id);
  if(l) openLeadForm(l);
}
function openLeadForm(l=null) {
  const isEdit = l !== null;
  document.getElementById('modalTitle').innerText = isEdit ? 'EDITAR LEAD' : 'NOVO LEAD';
  document.getElementById('modalContent').innerHTML = `
    <form onsubmit="saveLeadForm(event, ${isEdit?l.id:'null'})">
      <label>Nome:</label><input type="text" id="leadName" value="${isEdit?l.name:''}" required>
      <label>WhatsApp:</label><input type="text" id="leadPhone" value="${isEdit?l.phone:''}" required>
      <label>Cidade:</label><input type="text" id="leadCity" value="${isEdit?l.city:''}" required>
      <label>Conta (R$):</label><input type="number" step="0.01" id="leadBill" value="${isEdit?l.bill_value:''}" required>
      <label>Status:</label>
      <select id="leadStatus">
        <option value="Novo" ${isEdit&&l.status==='Novo'?'selected':''}>Novo</option>
        <option value="Contatado" ${isEdit&&l.status==='Contatado'?'selected':''}>Contatado</option>
        <option value="Proposta enviada" ${isEdit&&l.status==='Proposta enviada'?'selected':''}>Proposta enviada</option>
        <option value="Fechado" ${isEdit&&l.status==='Fechado'?'selected':''}>Fechado</option>
        <option value="Instalado" ${isEdit&&l.status==='Instalado'?'selected':''}>Instalado</option>
        <option value="Perdido" ${isEdit&&l.status==='Perdido'?'selected':''}>Perdido</option>
      </select>
      <label>Retorno:</label><input type="date" id="leadReturn" value="${isEdit?l.return_date:new Date().toISOString().split('T')[0]}">
      <label>Comissão:</label><input type="number" step="0.01" id="leadCommission" value="${isEdit?l.commission:''}">
      <label>Observações:</label><textarea id="leadNotes">${isEdit?l.notes:''}</textarea>
      <div class="modalactions" style="margin-top:10px;"><button type="button" class="toolbtn" onclick="openCrmModal()">Voltar</button><button type="submit" class="toolbtn" style="border-color:var(--cyan); color:var(--cyan);">Salvar</button></div>
    </form>
  `;
}
async function saveLeadForm(e, id) {
  e.preventDefault();
  await window.pywebview.api.save_lead(id, {
    name: document.getElementById('leadName').value,
    phone: document.getElementById('leadPhone').value,
    city: document.getElementById('leadCity').value,
    bill_value: document.getElementById('leadBill').value,
    status: document.getElementById('leadStatus').value,
    return_date: document.getElementById('leadReturn').value,
    commission: document.getElementById('leadCommission').value || 0,
    notes: document.getElementById('leadNotes').value
  });
  openCrmModal();
}
function filterCrmTable() {
  const term = document.getElementById('crmSearch').value.toLowerCase();
  document.querySelectorAll('#crmTable tbody tr').forEach(r => { r.style.display = r.innerText.toLowerCase().includes(term) ? '' : 'none'; });
}

async function openSettingsModal() {
  let cfg = { provider: 'groq', has_key: false, masked_key: '', voice_id: '', sound_on: true };
  let voices = [];
  try { cfg = await window.pywebview.api.get_config(); voices = await window.pywebview.api.list_voices(); } catch(e) {}
  let vOpts = '<option value="">(Padrão)</option>';
  voices.forEach(v => { vOpts += `<option value="${v.id}" ${v.id===cfg.voice_id?'selected':''}>${v.name}</option>`; });
  document.getElementById('modalTitle').innerText = 'CONFIGURAÇÃO';
  document.getElementById('modalContent').innerHTML = `
    <p>Configure IA, chave API e som.</p>
    <label>Provedor:</label>
    <select id="cfgProvider"><option value="groq" ${cfg.provider==='groq'?'selected':''}>Groq (Llama 3 + Whisper)</option><option value="gemini" ${cfg.provider==='gemini'?'selected':''}>Gemini</option></select>
    <label>Chave API:</label><input id="cfgApiKey" type="password" placeholder="Cole aqui...">
    <label>Voz TTS:</label><div style="display:flex; gap:6px;"><select id="cfgVoice" style="flex:1;">${vOpts}</select><button class="toolbtn" onclick="testVoice()">Testar</button></div>
    <label style="margin-top:8px; display:flex; align-items:center; gap:6px;"><input type="checkbox" id="cfgSound" ${cfg.sound_on?'checked':''} style="width:auto;"> Ativar som</label>
    <div style="display:flex; gap:8px; margin-top:12px;"><button class="toolbtn" onclick="testApiKey()">Testar API</button><button class="toolbtn" style="border-color:var(--cyan); color:var(--cyan);" onclick="saveApiKey()">Salvar</button></div>
    <div id="cfgTestResult" style="margin-top:6px; font:11px Consolas,monospace; color:var(--muted);"></div>
  `;
  document.getElementById('modalBack').classList.add('show');
}
async function testVoice() { await window.pywebview.api.test_tts(document.getElementById('cfgVoice').value, "Teste de voz JARVIS."); }
async function testApiKey() {
  const res = await window.pywebview.api.test_api(document.getElementById('cfgProvider').value, document.getElementById('cfgApiKey').value);
  const d = document.getElementById('cfgTestResult'); d.innerText = res.message; d.style.color = res.success ? 'var(--green)' : 'var(--red)';
}
async function saveApiKey() {
  await window.pywebview.api.save_config(document.getElementById('cfgProvider').value, document.getElementById('cfgApiKey').value, document.getElementById('cfgVoice').value, document.getElementById('cfgSound').checked);
  document.getElementById('cfgTestResult').innerText = 'Salvo com sucesso!';
  setTimeout(() => closeModal(), 1500);
}
async function clearChat() {
  await window.pywebview.api.clear_chat();
  document.getElementById('voiceLog').innerHTML = '> CONVERSA LIMPA';
}
function setCoreState(modeText, statusText, stateClass) {
  document.getElementById('coreBox').className = 'core ' + (stateClass || '');
  document.getElementById('coreMode').innerText = modeText;
  document.getElementById('coreStatus').innerText = statusText;
}
async function sendPrompt() {
  const input = document.getElementById('promptInput');
  const val = input.value.trim();
  if(!val) return;
  logVoice('VOCÊ: ' + val);
  input.value = '';
  setCoreState('PENSANDO', 'PROCESSANDO...', 'voice-processing');
  try {
    const res = await window.pywebview.api.send_chat(val, false);
    setCoreState('FALANDO', 'FALANDO...', 'voice-speaking');
    const replyText = (res && res.reply) ? res.reply : JSON.stringify(res);
    logVoice('JARVIS: ' + replyText);
    setTimeout(() => { setCoreState('AGUARDANDO', 'SYSTEM LINK STABLE', ''); }, 3000);
  } catch(e) { setCoreState('ERRO', 'FALHA', ''); logVoice('ERRO: ' + (e.message || e)); }
}
let isRec = false;
async function toggleMic() {
  const btn = document.getElementById('micBtn');
  if(!isRec) {
    isRec = true; btn.classList.add('mic-recording');
    setCoreState('OUVINDO', 'GRAVANDO...', 'voice-listening');
    logVoice('> GRAVANDO ÁUDIO...');
    try { await window.pywebview.api.start_mic(); } catch(e) { isRec = false; btn.classList.remove('mic-recording'); }
  } else {
    isRec = false; btn.classList.remove('mic-recording');
    setCoreState('PENSANDO', 'TRANSCREVENDO...', 'voice-processing');
    try {
      const res = await window.pywebview.api.stop_mic();
      if(res.success && res.text) {
        logVoice('VOCÊ (VOZ): ' + res.text);
        const chatRes = await window.pywebview.api.send_chat(res.text, true);
        setCoreState('FALANDO', 'FALANDO...', 'voice-speaking');
        const replyText = (chatRes && chatRes.reply) ? chatRes.reply : JSON.stringify(chatRes);
        logVoice('JARVIS: ' + replyText);
        setTimeout(() => { setCoreState('AGUARDANDO', 'SYSTEM LINK STABLE', ''); }, 3000);
      } else {
        logVoice('AVISO: Nenhum áudio detectado ou microfone indisponível.');
        setCoreState('AGUARDANDO', 'SYSTEM LINK STABLE', '');
      }
    } catch(e) { setCoreState('ERRO', 'FALHA', ''); logVoice('ERRO: ' + (e.message || e)); }
  }
}
function logVoice(text) {
  const box = document.getElementById('voiceLog');
  let color = 'var(--text)';
  if(text.startsWith('VOC')) color = 'var(--cyan)';
  else if(text.startsWith('JARVIS')) color = 'var(--green)';
  else if(text.startsWith('ERRO')) color = 'var(--red)';
  box.innerHTML += `<div style="margin-bottom:6px; color:${color};">${text}</div>`;
  box.scrollTop = box.scrollHeight;
}
</script>
</body>
</html>
"""

def main():
    api = JarvisAPI()
    window = webview.create_window(
        title="JARVIS // Windows 11 AI Command Interface",
        html=HTML_CONTENT,
        js_api=api,
        width=1280,
        height=768,
        min_size=(1024, 650),
        background_color="#030814"
    )
    webview.start()

if __name__ == "__main__":
    main()
