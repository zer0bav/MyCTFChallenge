from flask import (
    Flask,
    request,
    jsonify,
    render_template,
    redirect,
    session,
    url_for,
    render_template_string,
    flash,
)
from werkzeug.security import generate_password_hash, check_password_hash
import secrets
import os
import base64
import pickle
import requests
from lxml import etree
import json


app = Flask(__name__)
app.secret_key = secrets.token_hex(25)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

DATA_FILE = "user_data.json"


users_db = {}
user_scores = {}
user_completed_levels = {}

cache = {}

class Admin:
    """Pickle deserializasyon açığı için kullanılacak sınıf."""
    def __init__(self):
        self.is_admin = True

flags = {
    "level1": "INTR0VERT{y0u_f0und_w3lc0me_t0_intr0_0137}",
    "level2": "INTR0VERT{xx3_w4s_e4sy_4nd_y0u_kn0w_it_035}",
    "level3": "INTR0VERT{1d0r_1s_funny_with_n3g4tiv3_numb3r5_999}",
    "level4": "INTR0VERT{SSRF_0r_LF1_m4ybe_y0u_cry_55555513}",
    "level5": "INTR0VERT{c4ch3_p01s0n1ng_1s_n0t_4_g00d_for_st0mach}",
    "level6": "INTR0VERT{D3S3RI4L1Z4TI0N_1S_D4NG3R0US_with_p1ckle}",
    "level7": "INTR0VERT{SSTI_is_b4d_1d3a_d4ngerous_1n_c00k1e}",
    "level8": "INTR0VERT{L0C4L_H0ST_1S_S3CR3T_4L3V3L_8_f1n4l_flag_3xtr0v3rt}",
}

def json_error(message: str, status: int = 400):
    """Standart bir JSON hata yanıtı döndürür."""
    return jsonify({"status": "error", "message": message}), status

def require_auth(fn):
    """Decorator: Kullanıcının oturum açmış olup olmadığını kontrol eder."""
    def wrapper(*args, **kwargs):
        if not session.get("authenticated"):
            flash("Bu sayfaya erişmek için giriş yapmalısınız.", "danger")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    wrapper.__name__ = fn.__name__
    return wrapper

def require_level_completion(level_name: str):
    """Decorator: Bir sonraki seviyeye geçmek için önceki seviyenin tamamlanmasını kontrol eder."""
    def decorator(fn):
        def wrapper(*args, **kwargs):
            prev_level_map = {
                "level2": "level1",
                "level3": "level2",
                "level4": "level3",
                "level5": "level4",
                "level6": "level5",
                "level7": "level6",
                "level8": "level7"
            }
            prev_level = prev_level_map.get(level_name)
            if prev_level and prev_level not in session.get("completed_levels", []):
                flash(f"Lütfen önce {prev_level} seviyesini tamamlayın.", "danger")
                return redirect(url_for(prev_level))
            return fn(*args, **kwargs)
        wrapper.__name__ = fn.__name__
        return wrapper
    return decorator


def load_user_data():
    """Dosyadan kullanıcı verilerini yükler."""
    global users_db, user_scores, user_completed_levels
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as f:
                data = json.load(f)
                users_db = data.get("users_db", {})
                user_scores = data.get("user_scores", {})
                user_completed_levels = data.get("user_completed_levels", {})
        except json.JSONDecodeError:
            print("Uyarı: Kullanıcı verisi dosyası bozuk veya boş. Yeni dosya oluşturulacak.")
            users_db = {}
            user_scores = {}
            user_completed_levels = {}
    print("Kullanıcı verileri yüklendi.")

def save_user_data():
    """Kullanıcı verilerini dosyaya kaydeder."""
    with open(DATA_FILE, "w") as f:
        json.dump({
            "users_db": users_db,
            "user_scores": user_scores,
            "user_completed_levels": user_completed_levels
        }, f, indent=4)
    print("Kullanıcı verileri kaydedildi.")
-
@app.route("/")
@app.route("/login", methods=["GET", "POST"])
def login():
    if "username" in session:
        return redirect(url_for("scoreboard"))
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        if username in users_db and check_password_hash(users_db[username]["password"], password):
            session.clear()
            session["username"] = username
            session["authenticated"] = True
            session["completed_levels"] = user_completed_levels.get(username, [])
            session["score"] = user_scores.get(username, 0)
            flash("Giriş başarılı!", "success")
            return redirect(url_for("scoreboard"))
        else:
            flash("Geçersiz kullanıcı adı veya parola.", "danger")
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        if not username or not password:
            flash("Kullanıcı adı ve parola gerekli.", "danger")
            return redirect(url_for("register"))
        if username in users_db:
            flash("Kullanıcı adı zaten mevcut. Lütfen başka bir tane seçin.", "danger")
            return redirect(url_for("register"))

        users_db[username] = {
            "password": generate_password_hash(password),
        }
        user_scores[username] = 0
        user_completed_levels[username] = []

        # Kullanıcı kaydedildiğinde veriyi dosyaya yaz
        save_user_data()

        flash("Kayıt başarılı! Şimdi giriş yapabilirsiniz.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/logout")
@require_auth
def logout():
    session.clear()
    flash("Başarıyla çıkış yaptınız.", "info")
    return redirect(url_for("login"))

@app.route("/scoreboard")
def scoreboard():
    users_list = []
    for username, score in user_scores.items():
        users_list.append({
            "username": username,
            "score": score,
            "completed_levels": user_completed_levels.get(username, [])
        })
    users_list.sort(key=lambda x: x["score"], reverse=True)
    return render_template("scoreboard.html", users=users_list)

@app.route("/level1", methods=["GET"])
@require_auth
def level1():
    return render_template("level1.html")

@app.route("/success", methods=["GET"])
@require_auth
def success():
    if "level1" not in session.get("completed_levels", []):
        flash("Bu seviyeyi tamamlamadınız.", "danger")
        return redirect(url_for("level1"))
    return render_template("success.html", flag=flags["level1"])

@app.route("/success2", methods=["GET"])
@require_auth
def success2():
    if "level2" not in session.get("completed_levels", []):
        flash("Bu seviyeyi tamamlamadınız.", "danger")
        return redirect(url_for("level2"))
    return render_template("success2.html", flag=flags["level2"])

@app.route("/success3", methods=["GET"])
@require_auth
def success3():
    if "level3" not in session.get("completed_levels", []):
        flash("Bu seviyeyi tamamlamadınız.", "danger")
        return redirect(url_for("level3"))
    return render_template("success3.html", flag=flags["level3"])

@app.route("/success4", methods=["GET"])
@require_auth
def success4():
    if "level4" not in session.get("completed_levels", []):
        flash("Bu seviyeyi tamamlamadınız.", "danger")
        return redirect(url_for("level4"))
    return render_template("success4.html", flag=flags["level4"])

@app.route("/success5", methods=["GET"])
@require_auth
def success5():
    if "level5" not in session.get("completed_levels", []):
        flash("Bu seviyeyi tamamlamadınız.", "danger")
        return redirect(url_for("level5"))
    return render_template("success5.html", flag=flags["level5"])

@app.route("/success6", methods=["GET"])
@require_auth
def success6():
    if "level6" not in session.get("completed_levels", []):
        flash("Bu seviyeyi tamamlamadınız.", "danger")
        return redirect(url_for("level6"))
    return render_template("success6.html", flag=flags["level6"])

@app.route("/success7", methods=["GET"])
@require_auth
def success7():
    if "level7" not in session.get("completed_levels", []):
        flash("Bu seviyeyi tamamlamadınız.", "danger")
        return redirect(url_for("level7"))
    return render_template("success7.html", flag=flags["level7"])

@app.route("/success8", methods=["GET"])
@require_auth
def success8():
    if "level8" not in session.get("completed_levels", []):
        flash("Bu seviyeyi tamamlamadınız.", "danger")
        return redirect(url_for("level8"))
    return render_template("success8.html", flag=flags["level8"])

@app.route("/level2", methods=["GET"])
@require_auth
@require_level_completion("level2")
def level2():
    return render_template("level2.html")

@app.route("/level3", methods=["GET"])
@require_auth
@require_level_completion("level3")
def level3():
    return render_template("level3.html")

@app.route("/level4", methods=["GET"])
@require_auth
@require_level_completion("level4")
def level4():
    return render_template("level4.html")

@app.route("/level5", methods=["GET"])
@require_auth
@require_level_completion("level5")
def level5():
    return render_template("level5.html")

@app.route("/level6", methods=["GET"])
@require_auth
@require_level_completion("level6")
def level6():
    return render_template("level6.html")

@app.route("/level7", methods=["GET"])
@require_auth
@require_level_completion("level7")
def level7():
    return render_template("level7.html")

@app.route("/level8", methods=["GET"])
@require_auth
@require_level_completion("level8")
def level8():
    return render_template("level8.html")


def update_user_score(username, level_name):
    """Kullanıcının skorunu ve tamamlanan seviyelerini günceller."""
    if level_name not in session.get("completed_levels", []):
        session["completed_levels"] = session.get("completed_levels", []) + [level_name]
        session["score"] = session.get("score", 0) + 10
        user_completed_levels[username] = session["completed_levels"]
        user_scores[username] = session["score"]
       
        save_user_data()
        flash(f"Tebrikler! {level_name.upper()} seviyesini tamamladınız ve 10 puan kazandınız!", "success")
    else:
        flash("Bu seviyeyi zaten tamamladınız.", "info")

@app.route("/submit", methods=["POST"])
@require_auth
def submit_level1():
    user_data = request.form.get("flag")
    if user_data == flags["level1"]:
        update_user_score(session.get("username"), "level1")
        return redirect(url_for("success"))
    flash("Yanlış Flag, tekrar deneyin.", "danger")
    return redirect(url_for("level1"))

@app.route("/submit_level2", methods=["POST"])
@require_auth
def submit_level2():
    user_flag = request.form.get("flag2")
    if user_flag == flags["level2"]:
        update_user_score(session.get("username"), "level2")
        return redirect(url_for("success2"))
    flash("Yanlış Flag, tekrar deneyin.", "danger")
    return redirect(url_for("level2"))

@app.route("/submit_level3", methods=["POST"])
@require_auth
def submit_level3():
    user_data = request.form.get("flag3")
    if user_data == flags["level3"]:
        update_user_score(session.get("username"), "level3")
        return redirect(url_for("success3"))
    flash("Yanlış Flag, tekrar deneyin.", "danger")
    return redirect(url_for("level3"))

@app.route("/submit_level4", methods=["POST"])
@require_auth
def submit_level4():
    user_data = request.form.get("flag4")
    if user_data == flags["level4"]:
        update_user_score(session.get("username"), "level4")
        return redirect(url_for("success4"))
    flash("Yanlış Flag, tekrar deneyin.", "danger")
    return redirect(url_for("level4"))

@app.route("/submit_level5", methods=["POST"])
@require_auth
def submit_level5():
    user_data = request.form.get("flag5")
    if user_data == flags["level5"]:
        update_user_score(session.get("username"), "level5")
        return redirect(url_for("success5"))
    flash("Yanlış Flag, tekrar deneyin.", "danger")
    return redirect(url_for("level5"))

@app.route("/submit_level6", methods=["POST"])
@require_auth
def submit_level6():
    user_data = request.form.get("flag6")
    if user_data == flags["level6"]:
        update_user_score(session.get("username"), "level6")
        return redirect(url_for("success6"))
    flash("Yanlış flag, tekrar deneyin.", "danger")
    return redirect(url_for("level6"))

@app.route("/submit_level7", methods=["POST"])
@require_auth
def submit_level7():
    user_data = request.form.get("flag7")
    if user_data == flags["level7"]:
        update_user_score(session.get("username"), "level7")
        return redirect(url_for("success7"))
    flash("Yanlış flag, tekrar deneyin.", "danger")
    return redirect(url_for("level7"))

@app.route("/submit_level8", methods=["POST"])
@require_auth
def submit_level8():
    user_data = request.form.get("flag8")
    if user_data == flags["level8"]:
        update_user_score(session.get("username"), "level8")
        return redirect(url_for("success8"))
    flash("Yanlış Fag, tekrar deneyin.", "danger")
    return redirect(url_for("level8"))

@app.route("/level2_challenge", methods=["POST"])
@require_auth
def level2_challenge():
    if not session.get("authenticated"):
        return jsonify({"message": "Unauthorized"}), 401
    try:
        xml_data = request.data.decode("utf-8")


        parser = etree.XMLParser(resolve_entities=True)


        root = etree.fromstring(xml_data.encode("utf-8"), parser=parser)

        result = root.text.strip() if root.text else ""

        if result:
            return jsonify({"message": f"Success! Flag: {result}", "status": "success"}), 200

        return jsonify({"message": "Operation successful, but no expected output.", "status": "success"}), 200

    except etree.XMLSyntaxError as e:
        return jsonify({"message": f"XML Parsing Error: {str(e)}", "status": "error"}), 400
    except Exception as e:
        return jsonify({"message": f"An error occurred: {str(e)}", "status": "error"}), 500


@app.route("/level3_challenge", methods=["POST"])
@require_auth
def level3_challenge():
    data = request.get_json(silent=True) or {}
    user_id = (data.get("id") or "").lower()
    if user_id == "-3":
        return jsonify({"status": "success", "message": f"user3: id:-3 you nearly got it!"})
    elif user_id == "-5":
        return jsonify({"status": "success", "message": f"adm1n: id:-5 IDOR successful! Flag: {flags['level3']}"})
    elif user_id == "1":
        return jsonify({"status": "success", "message": "user1: id:1"})
    elif user_id == "1''":
        return jsonify({"status": "success", "message": "user1: id:1"})
    elif user_id in [
        "1''",
        '1""',
        "1 or 1=1",
        "1 or 1=1#",
        "1 or 1=1/*",
        "1 or 1=1;",
        "1 or 1=1;--",
        "1' or '1'='1",
        "\" or \"1\"=\"1",
        "' or '1'='1",
        "\" or \"1\"=\"1\"",
        "1' or '1'='1'--",
        "' or 'a'='a",
        "\" or \"a\"=\"a",
        "' or 1=1 --",
        "' or 1=1#",
        "' or 1=1/*",
        "admin' --",
        "admin' #",
        "admin'/*",
        "' or sleep(1) --",
    ]:
        return jsonify({"status": "success", "message": "user1: id:1"})

    elif user_id == "2":
        return jsonify({"status": "success", "message": "user2: id:2"})
    elif user_id == "3":
        return jsonify({"status": "success", "message": "user3: id:3"})
    elif user_id == "4":
        return jsonify({"status": "success", "message": "user4: id:4"})
    return jsonify({"status": "error", "message": "Invalid ID or user not found."})


@app.route("/level4_challenge", methods=["POST"])
@require_auth
def level4_challenge():
    data = request.get_json(silent=True) or {}
    url_input = data.get("url")
    if not url_input:
        return jsonify({"error": "Please enter a URL."}), 400



    if url_input.startswith("file:///"):
        filepath = url_input[7:]
        if not os.path.exists(filepath):
            return jsonify({"message": "File not found.", "output": ""}), 404
        try:
            with open(filepath, "r") as f:
                content = f.read()
            return jsonify({"message": "File successfully read.", "output": content})
        except Exception as e:
            return jsonify({"message": "File reading error.", "error": str(e)}), 500

    if url_input == "http://localhost:5000/level8_challenge" or url_input == "http://127.0.0.1:5000/level8":
        # Kullanıcının Level 7'yi tamamlayıp tamamlamadığını kontrol et
        if "level7" in session.get("completed_levels", []):
            return jsonify({
                "status": "success",
                "flag": flags["level8"]
            }), 200
        else:
            return jsonify({
                "status": "error",
                "message": "Level 8'e erişmek için önce Level 7'yi tamamlamalısın."
            }), 403 

    try:
        cookies = {"level4_completed": "true"}
        resp = requests.get(url_input, timeout=5, cookies=cookies)
        return jsonify({
            "message": "Request sent successfully.",
            "output": resp.text
        })
    except requests.exceptions.RequestException as e:
        return jsonify({"message": "Request could not be sent.", "error": str(e)}), 400


@app.route("/level5_challenge", methods=["GET"])
@require_auth
@require_level_completion("level5")
def level5_challenge():
    poison_header = request.headers.get("X-Forwarded-Host")
    cache_key = f"{request.full_path}_{poison_header}"

    if cache_key in cache:

        if poison_header:
            try:
                requests.post(poison_header, data={"flag": cache[cache_key]}, timeout=2)
            except Exception:
                pass
        return cache[cache_key], 200

    if poison_header:
        response_content = f"Cache poisoned with flag! Flag: {flags['level5']}"
        cache[cache_key] = response_content
        return "Poison attempt stored in cache.", 200


    response_content = f"Normal response. Server host: {request.headers.get('Host')}"
    cache[cache_key] = response_content
    return response_content, 200

@app.route("/level6_challenge", methods=["GET"])
@require_auth
def level6_challenge():

    serialized_data_b64 = request.cookies.get("serialized_data")
    if not serialized_data_b64:
        return jsonify({"message": ""}), 400

    try:
        serialized_data = base64.b64decode(serialized_data_b64)
        deserialized_object = pickle.loads(serialized_data)

        if isinstance(deserialized_object, Admin) and deserialized_object.is_admin:
            return jsonify({
                "message": f"Admin girişi başarılı! Flag: {flags['level6']}",
                "status": "success",
            }), 200

        return jsonify({
            "message": f"Nesne başarıyla işlendi, ancak admin yetkisi yok. İşlenen nesne: {str(deserialized_object)}",
            "status": "success",
        }), 200

    except Exception as e:

        return jsonify({"message": f"Bir hata oluştu: {str(e)}", "status": "error"}), 500



@app.route("/level7_challenge", methods=["GET", "POST"])
@require_auth
@require_level_completion("level7")
def level7_challenge():
    if request.method == "GET":
        return render_template("level7.html")

    if request.method == "POST":
        flags = {"level7": "INTR0VERT{SSTI_is_b4d_1d3a_d4ngerous_1n_c00k1e}}"}

        try:
            cookie_data = str(request.cookies)


            rendered = render_template_string(
                f"Cookie içerik: {cookie_data}",
                flags=flags
            )

            return jsonify({"message": rendered})
        except Exception as e:
            return jsonify({"message": f"Hata: {str(e)}"}), 400

@app.route("/level8_challenge", methods=["GET", "POST"])
@require_auth
def level8_challenge():

    if request.remote_addr not in ["127.0.0.1", "::1"]:
        return jsonify({
            "status": "error",
            "message": "This level can only be accessed from localhost!"
        }), 403

    level4_cookie = request.cookies.get("level4_completed")
    if level4_cookie != "true":
        return jsonify({
            "status": "error",
            "message": "You must complete Level4 first!"
        }), 403

    return jsonify({
        "status": "success",
        "flag": flags["level8"]
    }), 200


if __name__ == "__main__":
    
    load_user_data()
    app.run(debug=False, host='0.0.0.0', port=5000)
