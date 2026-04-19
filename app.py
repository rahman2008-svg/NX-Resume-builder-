"""
╔══════════════════════════════════════════════════════════╗
║          ResumeForge — World's Biggest Offline           ║
║              Resume Builder (Python Flask)               ║
║                  No AI | No API | 100% Free              ║
╚══════════════════════════════════════════════════════════╝

তৈরি করেছেন: তুমি নিজে, Termux দিয়ে 💪
চালাও: python app.py
তারপর browser-এ যাও: http://localhost:5000
"""

from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for
from datetime import datetime
import json
import os
import io

# ── PDF তৈরির জন্য (optional, থাকলে ভালো) ──
try:
    from weasyprint import HTML as WP_HTML
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False

app = Flask(__name__)
app.secret_key = "resumeforge-secret-2024"

# ── ডেটা স্টোরেজ (JSON ফাইলে সেভ হবে) ──
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)

def save_resume(resume_id, data):
    """Resume ডেটা JSON ফাইলে সেভ করে"""
    path = os.path.join(DATA_DIR, f"{resume_id}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def load_resume(resume_id):
    """JSON ফাইল থেকে Resume ডেটা লোড করে"""
    path = os.path.join(DATA_DIR, f"{resume_id}.json")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None

def get_all_resumes():
    """সব Resume-এর লিস্ট বের করে"""
    resumes = []
    if os.path.exists(DATA_DIR):
        for fname in os.listdir(DATA_DIR):
            if fname.endswith(".json"):
                rid = fname.replace(".json", "")
                data = load_resume(rid)
                if data:
                    resumes.append({
                        "id": rid,
                        "name": data.get("personal", {}).get("name", "নাম নেই"),
                        "title": data.get("personal", {}).get("title", ""),
                        "template": data.get("template", "classic"),
                        "updated": data.get("updated", ""),
                    })
    return sorted(resumes, key=lambda x: x["updated"], reverse=True)

# ═══════════════════════════════════════════
#                   ROUTES
# ═══════════════════════════════════════════

@app.route("/")
def home():
    """হোমপেজ — সব Resume দেখাবে"""
    resumes = get_all_resumes()
    return render_template("home.html", resumes=resumes)

@app.route("/new")
def new_resume():
    """নতুন Resume তৈরির পেজ"""
    resume_id = f"cv_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    empty_data = {
        "template": "classic",
        "personal": {
            "name": "", "title": "", "email": "", "phone": "",
            "location": "", "website": "", "photo": ""
        },
        "summary": "",
        "experience": [],
        "education": [],
        "skills": [],
        "languages": [],
        "certifications": [],
        "projects": [],
        "references": [],
        "updated": datetime.now().isoformat()
    }
    save_resume(resume_id, empty_data)
    return redirect(url_for("edit_resume", resume_id=resume_id))

@app.route("/edit/<resume_id>")
def edit_resume(resume_id):
    """Resume এডিট পেজ"""
    data = load_resume(resume_id)
    if not data:
        return redirect(url_for("home"))
    return render_template("editor.html", resume_id=resume_id, data=data)

@app.route("/preview/<resume_id>")
def preview_resume(resume_id):
    """Resume প্রিভিউ পেজ (print-ready)"""
    data = load_resume(resume_id)
    if not data:
        return redirect(url_for("home"))
    template = data.get("template", "classic")
    return render_template(f"templates/tpl_{template}.html", data=data, preview=True)

@app.route("/api/save/<resume_id>", methods=["POST"])
def api_save(resume_id):
    """API: Resume ডেটা সেভ করে (AJAX call থেকে)"""
    try:
        data = request.get_json()
        data["updated"] = datetime.now().isoformat()
        save_resume(resume_id, data)
        return jsonify({"success": True, "message": "সেভ হয়েছে ✓"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/load/<resume_id>")
def api_load(resume_id):
    """API: Resume ডেটা লোড করে"""
    data = load_resume(resume_id)
    if data:
        return jsonify(data)
    return jsonify({}), 404

@app.route("/api/delete/<resume_id>", methods=["DELETE"])
def api_delete(resume_id):
    """API: Resume ডিলিট করে"""
    path = os.path.join(DATA_DIR, f"{resume_id}.json")
    if os.path.exists(path):
        os.remove(path)
        return jsonify({"success": True})
    return jsonify({"success": False}), 404

@app.route("/download/html/<resume_id>")
def download_html(resume_id):
    """Resume HTML ফাইল হিসেবে ডাউনলোড"""
    data = load_resume(resume_id)
    if not data:
        return "Not found", 404
    template = data.get("template", "classic")
    html_content = render_template(f"templates/tpl_{template}.html", data=data, preview=True, standalone=True)
    buf = io.BytesIO(html_content.encode("utf-8"))
    name = data.get("personal", {}).get("name", "resume").replace(" ", "_")
    return send_file(buf, as_attachment=True,
                     download_name=f"{name}_resume.html",
                     mimetype="text/html")

@app.route("/download/pdf/<resume_id>")
def download_pdf(resume_id):
    """Resume PDF হিসেবে ডাউনলোড (weasyprint লাগবে)"""
    if not PDF_SUPPORT:
        return jsonify({"error": "PDF support নেই। pip install weasyprint চালাও।"}), 400
    data = load_resume(resume_id)
    if not data:
        return "Not found", 404
    template = data.get("template", "classic")
    html_content = render_template(f"templates/tpl_{template}.html", data=data, preview=True, standalone=True)
    pdf_bytes = WP_HTML(string=html_content).write_pdf()
    buf = io.BytesIO(pdf_bytes)
    name = data.get("personal", {}).get("name", "resume").replace(" ", "_")
    return send_file(buf, as_attachment=True,
                     download_name=f"{name}_resume.pdf",
                     mimetype="application/pdf")

@app.route("/duplicate/<resume_id>")
def duplicate_resume(resume_id):
    """Resume-এর কপি তৈরি করে"""
    data = load_resume(resume_id)
    if not data:
        return redirect(url_for("home"))
    new_id = f"cv_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    data["updated"] = datetime.now().isoformat()
    save_resume(new_id, data)
    return redirect(url_for("edit_resume", resume_id=new_id))

# ── App চালু করো ──
if __name__ == "__main__":
    print("╔══════════════════════════════════════╗")
    print("║     ResumeForge চালু হচ্ছে...       ║")
    print("║  Browser-এ যাও: http://localhost:5000 ║")
    print("║         Ctrl+C দিয়ে বন্ধ করো         ║")
    print("╚══════════════════════════════════════╝")
    app.run(debug=True, host="0.0.0.0", port=5000)
