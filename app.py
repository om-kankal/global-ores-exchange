# app.py – Flask Backend for Global Ore Exchange

from datetime import datetime, timedelta
import random
from flask import Flask, request, jsonify, make_response, send_from_directory, current_app
import mysql.connector
from mysql.connector import Error
import os
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
import uuid
from generate_bill import generate_auction_bill
import os
from datetime import datetime, timedelta, timezone
import calendar


# === Configuration ===
UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}
MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8 MB

# ⚠️ IMPORTANT: Replace 'your_mysql_password' with your actual MySQL root password
DB_CONFIG = {
    "host": "localhost",
    "database": "auction_app",
    "user": "root",
    "password": "mysqlpasswordthisis", 
}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH


# === Database helper ===
def get_db_connection():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except Error as e:
        current_app.logger.error("DB connection error: %s", e)
        return None


# === Utilities ===
def corsify(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    return response


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.before_request
def handle_options():
    if request.method == "OPTIONS":
        return corsify(make_response("", 200))


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    return response


# ------------------ REGISTER ------------------
@app.route("/register", methods=["POST"])
def register_user():
    data = request.get_json(silent=True) or {}
    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    user_type = data.get("user_type", "").strip().lower()

    if not (name and email and password and user_type):
        return corsify(make_response(jsonify({"status": "error", "message": "Missing required fields"}), 400))

    if user_type not in ("buyer", "seller"):
        return corsify(make_response(jsonify({"status": "error", "message": "Invalid user_type"}), 400))

    hashed_pw = generate_password_hash(password)

    conn = get_db_connection()
    if not conn:
        return corsify(make_response(jsonify({"status": "error", "message": "DB connection failed"}), 500))

    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (name, email, password, user_type) VALUES (%s, %s, %s, %s)",
            (name, email, hashed_pw, user_type)
        )
        conn.commit()
    except mysql.connector.IntegrityError:
        return corsify(make_response(jsonify({"status": "error", "message": "Email already exists"}), 409))
    except Exception as e:
        current_app.logger.exception("Error registering user")
        return corsify(make_response(jsonify({"status": "error", "message": "Server error"}), 500))
    finally:
        try:
            cursor.close()
            conn.close()
        except Exception:
            pass

    return corsify(jsonify({"status": "success", "message": "Registered successfully!"})), 201


# ------------------ LOGIN ------------------
@app.route("/login", methods=["POST"])
def login_user():
    data = request.get_json(silent=True) or {}
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    user_type = data.get("user_type", "").strip().lower()

    if not (email and password and user_type):
        return corsify(make_response(jsonify({"status": "error", "message": "Missing credentials"}), 400))

    conn = get_db_connection()
    if not conn:
        return corsify(make_response(jsonify({"status": "error", "message": "DB connection failed"}), 500))

    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email=%s AND user_type=%s", (email, user_type))
        user = cursor.fetchone()
        if user and check_password_hash(user["password"], password):
            return corsify(jsonify({"status": "success", "message": "Login successful"}))
        else:
            return corsify(make_response(jsonify({"status": "error", "message": "Invalid email or password"}), 401))
    except Exception:
        current_app.logger.exception("Login error")
        return corsify(make_response(jsonify({"status": "error", "message": "Server error"}), 500))
    finally:
        try:
            cursor.close()
            conn.close()
        except Exception:
            pass


# ------------------ CREATE AUCTION ------------------
@app.route('/create_auction', methods=["POST"])
def create_auction():
    seller_email = request.form.get("seller_email", "").strip().lower()
    if not seller_email:
        return corsify(make_response(jsonify({"status": "error", "message": "You must be logged in as a seller"}), 400))

    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    category = request.form.get("category", "").strip()
    starting_price = request.form.get("starting_price", "").strip()
    start_date = request.form.get("start_date", "").strip()
    end_date = request.form.get("end_date", "").strip()

    if not (title and starting_price and start_date and end_date):
        return corsify(make_response(jsonify({"status": "error", "message": "Missing required fields"}), 400))

    image = request.files.get("image")
    filename = None
    if image and image.filename:
        if not allowed_file(image.filename):
            return corsify(make_response(jsonify({"status": "error", "message": "Invalid image extension"}), 400))
        ext = secure_filename(image.filename).rsplit(".", 1)[1].lower()
        filename = f"{uuid.uuid4().hex}.{ext}"
        image.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

    conn = get_db_connection()
    if not conn:
        return corsify(make_response(jsonify({"status": "error", "message": "DB connection failed"}), 500))

    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO auctions
            (seller_email, title, description, category, starting_price, start_date, end_date, image_path, status)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (seller_email, title, description, category, starting_price, start_date, end_date, filename, "pending"))
        conn.commit()
    except Exception:
        current_app.logger.exception("Error creating auction")
        return corsify(make_response(jsonify({"status": "error", "message": "Server error"}), 500))
    finally:
        try:
            cursor.close()
            conn.close()
        except Exception:
            pass

    return corsify(jsonify({"status": "success", "message": "Auction Created Successfully"})), 201


# ------------------ Serve uploaded images ------------------
@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


# ------------------ My auctions ------------------
@app.route("/my_auctions", methods=["GET", "OPTIONS"])
def my_auctions():
    if request.method == "OPTIONS":
        return make_response("", 200)

    seller_email = request.args.get("seller_email", "").strip().lower()
    if not seller_email:
        return corsify(make_response(jsonify([]), 200))

    conn = get_db_connection()
    if not conn:
        return corsify(make_response(jsonify([]), 200))

    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM auctions WHERE seller_email=%s ORDER BY created_at DESC", (seller_email,))
        auctions = cursor.fetchall()
        return corsify(jsonify(auctions))
    except Exception:
        current_app.logger.exception("Error fetching auctions")
        return corsify(jsonify([]))
    finally:
        try:
            cursor.close()
            conn.close()
        except Exception:
            pass


# ------------------ DELETE AUCTION ------------------
@app.route("/delete_auction", methods=["POST"])
def delete_auction():
    data = request.get_json(silent=True) or {}
    auction_id = data.get("auction_id")

    if not auction_id:
        return corsify(make_response(jsonify({"status": "error", "message": "Missing auction_id"}), 400))

    conn = get_db_connection()
    if not conn:
        return corsify(make_response(jsonify({"status": "error", "message": "DB connection failed"}), 500))

    try:
        cursor = conn.cursor()
        cursor.execute("SELECT image_path FROM auctions WHERE auction_id=%s", (auction_id,))
        img = cursor.fetchone()
        cursor.execute("DELETE FROM auctions WHERE auction_id=%s", (auction_id,))
        conn.commit()

        if img and img[0]:
            img_path = os.path.join(app.config["UPLOAD_FOLDER"], img[0])
            if os.path.exists(img_path):
                os.remove(img_path)

        return corsify(jsonify({"status": "success", "message": "Auction Deleted Successfully"}))
    except Exception as e:
        current_app.logger.exception("Delete error")
        return corsify(make_response(jsonify({"status": "error", "message": "Server error"}), 500))
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass


# ------------------ UPDATE AUCTION ------------------
@app.route("/update_auction", methods=["POST"])
def update_auction():
    auction_id = request.form.get("auction_id", "").strip()
    if not auction_id.isdigit():
        return corsify(jsonify({"status": "error", "message": "Invalid auction_id"}))

    title = request.form.get("title")
    starting_price = request.form.get("starting_price")
    end_date = request.form.get("end_date")

    conn = get_db_connection()
    if not conn:
        return corsify(make_response(jsonify({"status": "error", "message": "DB connection failed"}), 500))

    try:
        cursor = conn.cursor()
        updates = []
        values = []

        if title and title.strip():
            updates.append("title=%s")
            values.append(title)

        if starting_price and starting_price.strip():
            try:
                float(starting_price)
                updates.append("starting_price=%s")
                values.append(starting_price)
            except:
                return corsify(jsonify({"status": "error", "message": "Invalid price format"}))

        if end_date and end_date.strip():
            updates.append("end_date=%s")
            values.append(end_date)

        if not updates:
            return corsify(jsonify({"status": "error", "message": "Nothing to update"}))

        values.append(auction_id)
        query = f"UPDATE auctions SET {', '.join(updates)} WHERE auction_id=%s"
        cursor.execute(query, tuple(values))
        conn.commit()

        return corsify(jsonify({"status": "success", "message": "Auction Updated Successfully"}))
    except Exception as e:
        current_app.logger.exception("Update error")
        return corsify(make_response(jsonify({"status": "error", "message": "Server error"}), 500))
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass


# ------------------ SEARCH AUCTIONS ------------------
@app.route("/search_auctions", methods=["GET"])
def search_auctions():
    query = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    
    conn = get_db_connection()
    if not conn:
        return corsify(make_response(jsonify({"status":"error","message":"DB error"}), 500))
    
    try:
        cursor = conn.cursor(dictionary=True)
        
        if query and category:
            cursor.execute("""
                SELECT auction_id, title, category, starting_price, current_price, 
                       image_path, status, end_date
                FROM auctions 
                WHERE (title LIKE %s OR description LIKE %s OR category LIKE %s) 
                AND category=%s AND status='active'
                ORDER BY created_at DESC
            """, (f"%{query}%", f"%{query}%", f"%{query}%", category))
        elif query:
            cursor.execute("""
                SELECT auction_id, title, category, starting_price, current_price, 
                       image_path, status, end_date
                FROM auctions 
                WHERE (title LIKE %s OR description LIKE %s OR category LIKE %s) 
                AND status='active'
                ORDER BY created_at DESC
            """, (f"%{query}%", f"%{query}%", f"%{query}%"))
        elif category:
            cursor.execute("""
                SELECT auction_id, title, category, starting_price, current_price, 
                       image_path, status, end_date
                FROM auctions 
                WHERE category=%s AND status='active'
                ORDER BY created_at DESC
            """, (category,))
        else:
            cursor.execute("""
                SELECT auction_id, title, category, starting_price, current_price, 
                       image_path, status, end_date
                FROM auctions 
                WHERE status='active'
                ORDER BY created_at DESC
            """)
        
        rows = cursor.fetchall()
        return corsify(jsonify({"status":"success", "auctions": rows}))
    except Exception:
        current_app.logger.exception("search error")
        return corsify(make_response(jsonify({"status":"error","message":"server error"}), 500))
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass


# ------------------ GET AUCTION BY ID ------------------
@app.route("/api/auction/<int:auction_id>", methods=["GET"])
def get_auction_api(auction_id):
    conn = get_db_connection()
    if not conn:
        return corsify(make_response(jsonify({"status":"error","message":"DB error"}), 500))
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT auction_id, title, description, starting_price, current_price, 
                   start_date, end_date, status, image_path, seller_email, category,
                   actual_start_time, winner_email, winning_bid
            FROM auctions WHERE auction_id=%s
        """, (auction_id,))
        row = cursor.fetchone()
        if not row:
            return corsify(make_response(jsonify({"status":"error","message":"not found"}), 404))
        
        # AUTO-CHECK: If active auction has expired, mark it as ended
        if row.get("status") == "active" and row.get("end_date"):
            now_utc = datetime.now(timezone.utc)
            end_dt = row["end_date"]
            if end_dt.tzinfo is None:
                end_dt = end_dt.replace(tzinfo=timezone.utc)
                if now_utc > end_dt:
                    cursor.execute("""
                        UPDATE auctions 
                        SET status='ended'
                        WHERE auction_id=%s
                    """, (auction_id,))
                    conn.commit()
                    row["status"] = "ended"
                    current_app.logger.info(f"Auto-expired auction {auction_id}")
        
        # Convert datetime to milliseconds for frontend
        if row.get("end_date"):
            row["end_date_ms"] = int(row["end_date"].replace(tzinfo=timezone.utc).timestamp() * 1000)
        else:
            row["end_date_ms"] = None
            
        if row.get("start_date"):
            row["start_date_ms"] = int(row["start_date"].replace(tzinfo=timezone.utc).timestamp() * 1000)
        else:
            row["start_date_ms"] = None
        
        if row.get("actual_start_time"):
            row["actual_start_time_ms"] = int(row["actual_start_time"].replace(tzinfo=timezone.utc).timestamp() * 1000)
        else:
            row["actual_start_time_ms"] = None
        
        # Ensure current_price is set
        if row.get("current_price") is None:
            row["current_price"] = float(row.get("starting_price") or 0.0)
        else:
            row["current_price"] = float(row["current_price"])
        
        # Add time remaining in seconds (for easier frontend calculation)
        if row.get("end_date") and row.get("status") == "active":
            time_left = (row["end_date"] - datetime.utcnow()).total_seconds()
            row["time_left_seconds"] = max(0, int(time_left))
        else:
            row["time_left_seconds"] = 0
        
        return corsify(jsonify({"status":"success","auction":row}))
    except Exception:
        current_app.logger.exception("get_auction_api error")
        return corsify(make_response(jsonify({"status":"error","message":"server error"}), 500))
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass

# ------------------ START AUCTION (15 MIN MAX) ------------------
@app.route("/start_auction", methods=["POST"])
def start_auction():
    data = request.get_json(silent=True) or {}
    auction_id = data.get("auction_id")
    
    if not auction_id:
        return corsify(make_response(jsonify({"status":"error","message":"Missing auction_id"}), 400))

    conn = get_db_connection()
    if not conn:
        return corsify(make_response(jsonify({"status":"error","message":"DB error"}), 500))
    
    try:
        cursor = conn.cursor(dictionary=True)
        
        # Get auction details
        cursor.execute("""
            SELECT auction_id, starting_price, seller_email, status 
            FROM auctions 
            WHERE auction_id=%s
        """, (auction_id,))
        
        auction = cursor.fetchone()
        
        if not auction:
            return corsify(make_response(jsonify({"status":"error","message":"Auction not found"}), 404))
        
        if auction['status'] == 'active':
            return corsify(make_response(jsonify({"status":"error","message":"Auction already active"}), 400))
        
        if auction['status'] == 'ended':
            return corsify(make_response(jsonify({"status":"error","message":"Auction has ended"}), 400))
        
        # Calculate times
        now = datetime.now(timezone.utc)
        end_dt = now + timedelta(minutes=15)  # EXACTLY 15 MINUTES
        
        # Update auction to ACTIVE
        cursor.execute("""
    UPDATE auctions 
    SET status='active', 
        actual_start_time=%s,
        start_date=%s,
        end_date=%s,
        current_price = IFNULL(current_price, %s)
    WHERE auction_id=%s
""", (now, now, end_dt, auction['starting_price'], auction_id))
        
        conn.commit()
        
        current_app.logger.info(f" Auction {auction_id} STARTED - Ends at {end_dt}")
        
        return corsify(jsonify({
            "status": "success", 
            "message": "Auction started successfully!",
            "auction_id": auction_id,
            "end_date_ms": int(end_dt.replace(tzinfo=timezone.utc).timestamp() * 1000),
            "start_date_ms": int(now.replace(tzinfo=timezone.utc).timestamp() * 1000),
            "starting_price": float(auction['starting_price']),
            "duration_minutes": 15
        }))
        
    except Exception as e:
        current_app.logger.exception("❌ start_auction error")
        return corsify(make_response(jsonify({"status":"error","message":"Server error: " + str(e)}), 500))
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass



# ------------------ ACTIVE AUCTIONS ------------------
@app.route("/api/active_auctions", methods=["GET"])
def active_auctions():
    conn = get_db_connection()
    if not conn:
        return corsify(make_response(jsonify({"status":"error","message":"DB connection failed"}), 500))

    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT auction_id, title, category, current_price, starting_price, 
                   image_path, end_date
            FROM auctions
            WHERE status='active'
            ORDER BY created_at DESC
        """)
        rows = cursor.fetchall()
        for row in rows:
            if row.get("end_date"):
                row["end_date_ms"] = int(row["end_date"].replace(tzinfo=timezone.utc).timestamp() * 1000)
        return corsify(jsonify({"status":"success","auctions":rows}))
    except Exception as e:
        current_app.logger.exception("active_auctions error")
        return corsify(make_response(jsonify({"status":"error","message":"server error"}), 500))
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass



# ------------------ GET ALL AUCTIONS (for buyer dashboard) ------------------
@app.route("/api/all_auctions", methods=["GET"])
def all_auctions():
    conn = get_db_connection()
    if not conn:
        return corsify(make_response(jsonify({"status":"error","message":"DB connection failed"}), 500))

    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT auction_id, title, category, starting_price, current_price, 
                   image_path, status, end_date, seller_email, description,
                   winner_email, winning_bid
            FROM auctions
            ORDER BY 
                CASE status
                    WHEN 'active' THEN 1
                    WHEN 'pending' THEN 2
                    WHEN 'ended' THEN 3
                END,
                created_at DESC
        """)
        rows = cursor.fetchall()
        for row in rows:
            if row.get("end_date"):
                try:
                    row["end_date_ms"] = int(row["end_date"].replace(tzinfo=timezone.utc).timestamp() * 1000)
                except:
                    row["end_date_ms"] = None
        return corsify(jsonify({"status":"success","auctions":rows}))
    except Exception as e:
        current_app.logger.exception("all_auctions error")
        return corsify(make_response(jsonify({"status":"error","message":"server error"}), 500))
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass


# ------------------ END AUCTION (called when time expires) ------------------
@app.route("/api/end_auction", methods=["POST"])
def end_auction():
    data = request.get_json(silent=True) or {}
    auction_id = data.get("auction_id")
    winner_email = data.get("winner_email", "No bids")
    winning_bid = data.get("winning_bid", 0)
    
    if not auction_id:
        return corsify(make_response(jsonify({"status":"error","message":"Missing auction_id"}), 400))

    conn = get_db_connection()
    if not conn:
        return corsify(make_response(jsonify({"status":"error","message":"DB connection failed"}), 500))

    try:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE auctions 
            SET status='ended', 
                winner_email=%s, 
                winning_bid=%s,
                current_price=%s
            WHERE auction_id=%s
        """, (winner_email, winning_bid, winning_bid, auction_id))
        conn.commit()
        
        current_app.logger.info(f"Auction {auction_id} ended. Winner: {winner_email}, Bid: {winning_bid}")
        
        return corsify(jsonify({"status":"success","message":"Auction ended successfully"}))
    except Exception:
        current_app.logger.exception("end_auction error")
        return corsify(make_response(jsonify({"status":"error","message":"server error"}), 500))
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass


# ------------------ AUTO-EXPIRE PENDING AUCTIONS (15 min check) ------------------
@app.route("/api/expire_pending_auctions", methods=["POST"])
def expire_pending_auctions():
    conn = get_db_connection()
    if not conn:
        return corsify(make_response(jsonify({"status":"error","message":"DB connection failed"}), 500))

    try:
        cursor = conn.cursor()
        # Expire pending auctions that are more than 15 minutes old
        cursor.execute("""
            UPDATE auctions 
            SET status='ended'
            WHERE status='pending' 
            AND TIMESTAMPDIFF(MINUTE, created_at, NOW()) > 15
        """)
        expired_count = cursor.rowcount
        conn.commit()
        
        current_app.logger.info(f"Expired {expired_count} pending auctions")
        
        return corsify(jsonify({
            "status":"success",
            "message":f"Expired {expired_count} pending auctions",
            "count": expired_count
        }))
    except Exception:
        current_app.logger.exception("expire_pending_auctions error")
        return corsify(make_response(jsonify({"status":"error","message":"server error"}), 500))
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass




# ------------------ GENERATE & DOWNLOAD BILL ------------------
@app.route("/api/generate_bill/<int:auction_id>", methods=["GET"])
def generate_bill_api(auction_id):
    """Generate and download auction bill PDF"""
    
    # Get user email from query params
    user_email = request.args.get('email', '').strip().lower()
    
    if not user_email:
        return corsify(make_response(jsonify({"status":"error","message":"Email required"}), 400))
    
    conn = get_db_connection()
    if not conn:
        return corsify(make_response(jsonify({"status":"error","message":"DB error"}), 500))
    
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT 
                auction_id, title, description, category, starting_price,
                winner_email, winning_bid, seller_email, start_date, end_date,
                status
            FROM auctions 
            WHERE auction_id=%s
        """, (auction_id,))
        
        auction = cursor.fetchone()
        
        if not auction:
            return corsify(make_response(jsonify({"status":"error","message":"Auction not found"}), 404))
        
        # Check authorization: only winner and seller can download
        if user_email != auction['winner_email'] and user_email != auction['seller_email']:
            return corsify(make_response(jsonify({"status":"error","message":"Unauthorized: Only winner and seller can download bill"}), 403))
        
        # Check if auction has ended
        if auction['status'] != 'ended':
            return corsify(make_response(jsonify({"status":"error","message":"Auction not yet ended"}), 400))
        
        # Prepare data for bill generation
        bill_data = {
            'auction_id': auction['auction_id'],
            'title': auction['title'],
            'description': auction['description'],
            'category': auction['category'],
            'starting_price': auction['starting_price'],
            'winning_bid': auction['winning_bid'] or 0,
            'winner_email': auction['winner_email'] or 'No Winner',
            'seller_email': auction['seller_email'],
            'start_date': auction['start_date'].strftime('%d %B %Y, %I:%M %p') if auction['start_date'] else 'N/A',
            'end_date': auction['end_date'].strftime('%d %B %Y, %I:%M %p') if auction['end_date'] else 'N/A',
        }
        
        # Generate PDF
        bills_folder = 'bills'
        os.makedirs(bills_folder, exist_ok=True)
        
        filename = f"auction_bill_{auction_id}_{user_email.replace('@', '_at_')}.pdf"
        filepath = os.path.join(bills_folder, filename)
        
        success = generate_auction_bill(bill_data, filepath)
        
        if not success:
            return corsify(make_response(jsonify({"status":"error","message":"Failed to generate bill"}), 500))
        
        # Send file
        return send_from_directory(bills_folder, filename, as_attachment=True, 
                                   download_name=f"Auction_Bill_{auction_id}.pdf")
        
    except Exception as e:
        current_app.logger.exception("generate_bill error")
        return corsify(make_response(jsonify({"status":"error","message":"Server error"}), 500))
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass


# ------------------ END AUCTION MANUALLY (by seller) ------------------
@app.route("/api/end_auction_manual", methods=["POST"])
def end_auction_manual():
    """Allow seller to manually end auction"""
    data = request.get_json(silent=True) or {}
    auction_id = data.get("auction_id")
    seller_email = data.get("seller_email", "").strip().lower()
    
    if not auction_id or not seller_email:
        return corsify(make_response(jsonify({"status":"error","message":"Missing required fields"}), 400))
    
    conn = get_db_connection()
    if not conn:
        return corsify(make_response(jsonify({"status":"error","message":"DB error"}), 500))
    
    try:
        cursor = conn.cursor(dictionary=True)
        
        # Verify seller owns this auction
        cursor.execute("SELECT seller_email, status FROM auctions WHERE auction_id=%s", (auction_id,))
        auction = cursor.fetchone()
        
        if not auction:
            return corsify(make_response(jsonify({"status":"error","message":"Auction not found"}), 404))
        
        if auction['seller_email'] != seller_email:
            return corsify(make_response(jsonify({"status":"error","message":"Unauthorized"}), 403))
        
        if auction['status'] == 'ended':
            return corsify(make_response(jsonify({"status":"error","message":"Auction already ended"}), 400))
        
        # Get highest bid info (will be updated by WebSocket, but we can also check here)
        cursor.execute("""
            UPDATE auctions 
            SET status='ended'
            WHERE auction_id=%s
        """, (auction_id,))
        conn.commit()
        
        return corsify(jsonify({"status":"success","message":"Auction ended by seller"}))
        
    except Exception:
        current_app.logger.exception("end_auction_manual error")
        return corsify(make_response(jsonify({"status":"error","message":"Server error"}), 500))
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass









if __name__ == "__main__":
    print(" Starting Flask API Server on http://127.0.0.1:5000")
    print("  Make sure MySQL is running and password is correct!")
    app.run(debug=True, host='127.0.0.1', port=5000)