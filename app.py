from flask import Flask, render_template, request, redirect
import oracledb

app = Flask(__name__)

# =====================================================
# ORACLE DATABASE CONNECTION
# =====================================================

connection = oracledb.connect(
    user="system",
    password="aash2120",
    dsn="localhost:1521/FREE"
)

cursor = connection.cursor()

print("ORACLE CONNECTED SUCCESSFULLY")

# =====================================================
# LOGIN PAGE
# =====================================================

@app.route('/', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        cursor.execute("""
        SELECT *
        FROM users
        WHERE email = :1
        AND password = :2
        """,
        [
            email,
            password
        ])

        user = cursor.fetchone()

        if user:

            return redirect('/home')

        else:

            return """
            <h2 style='font-family:sans-serif;
                       text-align:center;
                       margin-top:50px;
                       color:red;'>

            Invalid Login Credentials

            </h2>
            """

    return render_template('login.html')

# =====================================================
# SIGNUP PAGE
# =====================================================

@app.route('/signup', methods=['GET', 'POST'])
def signup():

    if request.method == 'POST':

        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        password = request.form['password']

        # =============================================
        # CHECK EXISTING USER
        # =============================================

        cursor.execute("""
        SELECT *
        FROM users
        WHERE email = :1
        """,
        [email])

        existing_user = cursor.fetchone()

        if existing_user:

            return """
            <h2 style='font-family:sans-serif;
                       text-align:center;
                       margin-top:50px;
                       color:red;'>

            Email Already Exists

            </h2>
            """

        # =============================================
        # INSERT USER
        # =============================================

        cursor.execute("""
        INSERT INTO users(
            name,
            email,
            password,
            phone
        )
        VALUES(
            :1,:2,:3,:4
        )
        """,
        [
            name,
            email,
            password,
            phone
        ])

        connection.commit()

        return redirect('/')

    return render_template('signup.html')

# =====================================================
# HOME PAGE
# =====================================================

@app.route('/home')
def home():

    # =============================================
    # FETCH ROOMS
    # =============================================

    cursor.execute("""
    SELECT room_id,
           room_type,
           base_price,
           capacity,
           description
    FROM rooms
    ORDER BY room_id
    """)

    rooms = cursor.fetchall()

    # =============================================
    # FETCH PACKAGES
    # =============================================

    cursor.execute("""
    SELECT package_id,
           package_name,
           base_price
    FROM packages
    ORDER BY package_id
    """)

    packages = cursor.fetchall()

    # =============================================
    # FETCH ACTIVITIES
    # =============================================

    cursor.execute("""
    SELECT activity_id,
           name,
           base_price
    FROM activities
    ORDER BY activity_id
    """)

    activities = cursor.fetchall()

    return render_template(
        'index.html',
        rooms=rooms,
        packages=packages,
        activities=activities
    )

# =====================================================
# BOOKING ROUTE
# =====================================================

@app.route('/book', methods=['POST'])
def book():

    # =============================================
    # GET FORM DATA
    # =============================================

    user_name = request.form['name']
    user_email = request.form['email']

    room_id = request.form['room_id']

    check_in = request.form['check_in']
    check_out = request.form['check_out']

    package_id = request.form.get('package_id')
    activity_id = request.form.get('activity_id')

    message = request.form.get('message')

    # =============================================
    # GET USER ID
    # =============================================

    cursor.execute("""
    SELECT user_id
    FROM users
    WHERE email = :1
    """,
    [user_email])

    user = cursor.fetchone()

    if not user:

        return """
        <h2 style='font-family:sans-serif;
                   text-align:center;
                   margin-top:50px;
                   color:red;'>

        User Not Found.
        Please Login Again.

        </h2>
        """

    user_id = user[0]

    # =============================================
    # GET ROOM PRICE
    # =============================================

    cursor.execute("""
    SELECT base_price
    FROM rooms
    WHERE room_id = :1
    """,
    [room_id])

    room = cursor.fetchone()

    room_price = room[0]

    total_amount = room_price

    # =============================================
    # PACKAGE PRICE
    # =============================================

    if package_id:

        cursor.execute("""
        SELECT base_price
        FROM packages
        WHERE package_id = :1
        """,
        [package_id])

        package = cursor.fetchone()

        if package:

            total_amount += package[0]

    # =============================================
    # INSERT RESERVATION
    # =============================================

    insert_reservation = """
    INSERT INTO reservations(
        user_id,
        room_id,
        check_in,
        check_out,
        booking_type,
        base_amount,
        discount_amount,
        total_amount,
        status
    )
    VALUES(
        :1,
        :2,
        TO_DATE(:3, 'YYYY-MM-DD'),
        TO_DATE(:4, 'YYYY-MM-DD'),
        :5,
        :6,
        :7,
        :8,
        :9
    )
    """

    booking_type = "Package" if package_id else "Stay_Only"

    discount_amount = 0

    status = "Confirmed"

    cursor.execute(
        insert_reservation,
        [
            user_id,
            room_id,
            check_in,
            check_out,
            booking_type,
            room_price,
            discount_amount,
            total_amount,
            status
        ]
    )

    connection.commit()

    # =============================================
    # GET RESERVATION ID
    # =============================================

    cursor.execute("""
    SELECT MAX(res_id)
    FROM reservations
    """)

    reservation = cursor.fetchone()

    res_id = reservation[0]

    # =============================================
    # INSERT ACTIVITY
    # =============================================

    if activity_id:

        try:

            cursor.execute("""
            INSERT INTO reservation_activities(
                res_id,
                activity_id
            )
            VALUES(
                :1,:2
            )
            """,
            [
                res_id,
                activity_id
            ])

            connection.commit()

        except:
            pass

    # =============================================
    # INSERT BILL
    # =============================================

    try:

        cursor.execute("""
        INSERT INTO bills(
            res_id,
            grand_total,
            notes
        )
        VALUES(
            :1,:2,:3
        )
        """,
        [
            res_id,
            total_amount,
            message
        ])

        connection.commit()

    except:
        pass

    return redirect('/home')

# =====================================================
# ADMIN DASHBOARD
# =====================================================

@app.route('/admin')
def admin():

    cursor.execute("""
    SELECT
        r.res_id,
        u.name,
        rm.room_type,
        r.check_in,
        r.check_out,
        r.total_amount,
        r.status
    FROM reservations r
    JOIN users u
    ON r.user_id = u.user_id
    JOIN rooms rm
    ON r.room_id = rm.room_id
    ORDER BY r.res_id DESC
    """)

    reservations = cursor.fetchall()

    return render_template(
        'admin.html',
        reservations=reservations
    )

# =====================================================
# RUN APP
# =====================================================

if __name__ == '__main__':
    app.run(debug=True)