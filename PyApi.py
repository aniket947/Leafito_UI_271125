from xml.etree.ElementInclude import include
from flask import  Flask,request
from flask_cors import CORS
import mysql.connector
import json
import uuid
import random
import datetime
import http.client
import razorpay

#########################################################

# Test
config = {
  'user': 'root',
  'password': 'CreatePaving@1',
  'host': 'localhost',
  'database': 'dev',
  'raise_on_warnings': True
}

RAZORPAY_KEY_ID = "rzp_test_LIvodQ3t9tgCuU"
RAZORPAY_KEY_SECRET = "vcguYzvzMzoIwp0vMICQlfOf"
#########################################################

#Live
# config = {
#   'user': 'lft_new_user',
#   'password': '4LF.v}pm6X7,',
#   'host': 'localhost',
#   'port': '3306',
#   'database': 'leafito_dev',
#   'raise_on_warnings': True
# }

# RAZORPAY_KEY_ID = "rzp_live_KvW4eJVqjmAFai"
# RAZORPAY_KEY_SECRET = "Remn2YBCvfSZWrwuYAncq7aj"

###########################################################

app = Flask(__name__)
CORS(app)


# Razorpay client initialization
razorpay_client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))

@app.route("/")
def checkAPIdummy():
    return "Successfully tested"

@app.route('/dbConnectionCheck')
def checkAPIDBConnection():
    conn = mysql.connector.connect(**config)
    # Check if the connection was successful
    if conn.is_connected():
        return "Successfully connected to MySQL database"

    # Close the cursor and connection
    conn.close()

@app.route("/generateOtp", methods=['POST'])
def getOtpData():
    if request.is_json:

        random_int = random.randint(100000, 999999)
        data = request.get_json()  # Get the JSON data
        parsedModel = json.loads(json.dumps(data))
        # if parsedModel['contactNo'] == "8975558450":#Hansraj_admin
        #     random_int = 444444
        # if parsedModel['contactNo'] == "8275007669":#Ganesh_admin
        #     random_int = 666666
        if parsedModel['contactNo'] == "7843006945":#Anup_admin
            random_int = 222222
        # if parsedModel['contactNo'] == "8421522975":#Aniket
        #     random_int = 888888
        otpObj = checkIfContactNoAlreadyExistsInOTP(parsedModel)
        if otpObj == None:
            new_OtpGuid = str(uuid.uuid4())
            conn = mysql.connector.connect(**config)
            cursor = conn.cursor()
            sql = "INSERT INTO otp (ID, OTP, CONTACT_NO, EXPIRATION_DATE_TIME, CREATED_DATE, UPDATED_DATE) VALUES (%s, %s, %s, %s, %s, %s)"
            val = (new_OtpGuid, random_int ,parsedModel['contactNo'], datetime.datetime.now() + datetime.timedelta(minutes=10) , datetime.datetime.now(), datetime.datetime.now())
            cursor.execute(sql, val)
            sqlQuery = "INSERT INTO otptrail ( ID, OTP, CONTACT_NO, EXPIRATION_DATE_TIME, CREATED_DATE) VALUES (%s, %s,%s, %s,%s)"
            values = (new_OtpGuid, random_int ,parsedModel['contactNo'], datetime.datetime.now() + datetime.timedelta(minutes=10) , datetime.datetime.now())
            cursor.execute(sqlQuery, values)
            conn.commit()
            cursor.close()
            conn.close()
        else:
            new_OtpGuid = str(uuid.uuid4())
            conn = mysql.connector.connect(**config)
            cursor = conn.cursor()
            sql = "UPDATE otp SET OTP = %s, EXPIRATION_DATE_TIME = %s, UPDATED_DATE = %s  WHERE CONTACT_NO= %s"
            val = (random_int, datetime.datetime.now() + datetime.timedelta(minutes=10) , datetime.datetime.now(), parsedModel['contactNo'])
            cursor.execute(sql, val)
            sqlQuery = "INSERT INTO otptrail ( ID, OTP, CONTACT_NO, EXPIRATION_DATE_TIME, CREATED_DATE) VALUES (%s, %s,%s, %s,%s)"
            values = (new_OtpGuid, random_int ,parsedModel['contactNo'], datetime.datetime.now() + datetime.timedelta(minutes=10) , datetime.datetime.now())
            cursor.execute(sqlQuery, values)
            conn.commit()
            cursor.close()
            conn.close()

        sendOTPSMS(parsedModel['contactNo'], random_int)
        return data
    
    return "data is not in correct json format"

@app.route("/getUsers", methods=['POST'])
def verifyOtp():   
    if request.is_json:
        data = request.get_json()  # Get the JSON data
        parsedModel = json.loads(json.dumps(data))
        isValidOtp = checkValidOtp(parsedModel)
        if isValidOtp == None:
            return {"error": "Enter Valid OTP"}
        else:
            userObj = checkIfUserAlreadyExist(parsedModel)
            if userObj == None:
                newUserId = str(uuid.uuid4())
                insertUser(parsedModel, newUserId)
                userObj = loadUser(newUserId)
                sendWelcomeSMS(userObj[3])
                return {"id": userObj[0], "firstName": userObj[1], "lastName": userObj[2], "contactNo": userObj[3], "emailId": userObj[4], "gender": userObj[5] , "address": userObj[6], "pincode": userObj[7] , "isAdmin": userObj[8], "createdDate": userObj[11], "createdBy": userObj[12] , "updatedDate": userObj[13], "updatedBy": userObj[14]}
            else:
                return {"id": userObj[0], "firstName": userObj[1], "lastName": userObj[2], "contactNo": userObj[3], "emailId": userObj[4], "gender": userObj[5] , "address": userObj[6], "pincode": userObj[7] ,"isAdmin": userObj[8],  "createdDate": userObj[11], "createdBy": userObj[12] , "updatedDate": userObj[13], "updatedBy": userObj[14]}
    return {"error": "Data is not in correct json format"} 

@app.route("/placeOrder", methods=['POST'])
def saveOrderData():
    if request.is_json:
        conn = mysql.connector.connect(**config)
        cursor = conn.cursor()
        data = request.get_json()  # Get the JSON data
        parsedModel = json.loads(json.dumps(data))
        new_orderId = str(uuid.uuid4())
        orderNo = getOrderNo()
        sql = "INSERT INTO orders ( ORDER_ID, ORDER_NO, US_ID, FIRST_NAME, LAST_NAME, ADDRESS,CITY,PINCODE,CONTACT_NO,EMAIL_ID,NOTES,ORDERED_DATE, PAYMENT_STATUS, Amount) VALUES (%s, %s,%s, %s,%s, %s,%s, %s,%s, %s,%s,%s,%s,%s)"
        val = (new_orderId, orderNo, parsedModel['userId'],parsedModel['firstName'], parsedModel['lastName'], parsedModel['address'], parsedModel['city'], parsedModel['zipcode'], parsedModel['contactNo'],parsedModel['emailId'],parsedModel['notes'],  datetime.datetime.now(), "Pending", parsedModel['amount'])
        cursor.execute(sql, val)

        for item in parsedModel['cartDetails']:
            new_Id = str(uuid.uuid4())
            sqlQuery = "INSERT INTO orders_details ( ID, ORDER_ID, PRODUCT,SUBSCRIPTION_DURATION,STATUS, IS_DELETED) VALUES (%s, %s,%s,%s, %s,%s)"
            values = (new_Id, new_orderId, item['product'], item['subscription_duration'],"ACTIVE", 0)
            cursor.execute(sqlQuery, values)
            addSchedules(new_Id, item['subscription_duration'], parsedModel['userId'])

        conn.commit()
        cursor.close()
        conn.close()
        return { "orderId": new_orderId }
    
    return "data is not in correct json format"

@app.route("/resumeSubscription", methods=['POST'])
def resumeSubscription():
    if request.is_json:
        conn = mysql.connector.connect(**config)
        cursor = conn.cursor()
        data = request.get_json()  # Get the JSON data
        parsedModel = json.loads(json.dumps(data))
        sql = "SELECT * FROM order_schedule WHERE IS_DELIVERED=0 and ORDER_DETAIL_ID = '" + parsedModel['orderDetailId'] + "' and SCHEDULE_DELIVERY_DATE is null"
        cursor.execute(sql)
        orderSchedules = cursor.fetchall()

        if parsedModel["subscription"] == "Monthly":
            toDays = 31
        else:
            toDays = 8

        scheduleDates = getMWFDates(toDays)

        for index, schedule in enumerate(orderSchedules):
            conn = mysql.connector.connect(**config)
            cursor = conn.cursor()
            sqlQuery = "UPDATE order_schedule set schedule_delivery_date = '" + scheduleDates[index].strftime('%Y-%m-%d %H:%M:%S') + "' WHERE ID='" + str(schedule[0]) + "'"
            cursor.execute(sqlQuery)
            conn.commit()
            cursor.close()
            conn.close()

        conn = mysql.connector.connect(**config)
        cursor = conn.cursor()
        sql = "update orders_details set STATUS = 'ACTIVE' where ID = '" + parsedModel['orderDetailId'] + "'"
        cursor.execute(sql)
        conn.commit()
        cursor.close()
        conn.close()
        return data
    
    return "data is not in correct json format"

@app.route("/pauseSubscription", methods=['POST'])
def pauseSubscription():
    if request.is_json:
        conn = mysql.connector.connect(**config)
        cursor = conn.cursor()
        data = request.get_json()  # Get the JSON data
        parsedModel = json.loads(json.dumps(data))
        sql = "update orders_details set STATUS = 'PAUSED' where ID = '" + parsedModel['orderDetailId'] + "'"
        cursor.execute(sql)

        sql = "update order_schedule set schedule_delivery_date = null WHERE IS_DELIVERED=0 and ORDER_DETAIL_ID = '" + parsedModel['orderDetailId'] + "' and SCHEDULE_DELIVERY_DATE >= CURDATE() + INTERVAL 1 DAY"
        cursor.execute(sql)

        conn.commit()
        cursor.close()
        conn.close()
        return data
    
    return "data is not in correct json format"

@app.route("/updateOrderPaymentStatus", methods=['POST'])
def updateOrderPaymentStatus():
    if request.is_json:
        conn = mysql.connector.connect(**config)
        cursor = conn.cursor()
        data = request.get_json()  # Get the JSON data
        parsedModel = json.loads(json.dumps(data))
        sql = "update orders set PAYMENT_STATUS = '" + parsedModel['paymentStatus'] + "' where ORDER_ID = '" + parsedModel['orderId'] + "'"
        cursor.execute(sql)
        conn.commit()
        cursor.close()
        conn.close()
        addPaymentDetails(parsedModel)
        if parsedModel['paymentStatus'] == "Completed":
            deleteCartItems(parsedModel['userId'])
            conn = mysql.connector.connect(**config)
            cursor = conn.cursor()
            selectQuery = "select CONTACT_NO,ORDER_NO,Amount from orders where ORDER_ID = '" + parsedModel['orderId'] + "'"
            cursor.execute(selectQuery)
            orderObj = cursor.fetchone()
            cursor.close()
            conn.close()
            # TODO: Need to remove below code once order place msg approved
            sendOTPSMS("8975558450", 1111111111)
            sendOTPSMS("8275007669", 1111111111)
            sendOTPSMS("7843006945", 1111111111)
            sendOrderConfirmationSMS(orderObj[0][0],orderObj[0][1],orderObj[0][2])
        return data
    
    return "data is not in correct json format"

@app.route("/scheduledOrders", methods=['POST'])
def getAllScheduleOrderInfo():
    if request.is_json:
        conn = mysql.connector.connect(**config)
        data = request.get_json()  # Get the JSON data
        parsedModel = json.loads(json.dumps(data))
        cursor = conn.cursor()

        selectQuery = "SELECT * FROM vw_order_schedules_info WHERE US_ID = '" + parsedModel['id'] + "' AND PAYMENT_STATUS='Completed' AND IS_DELETED = 0 ORDER BY CREATED_DATE ASC"
        cursor.execute(selectQuery)

        orders = cursor.fetchall()
        conn.commit()
        cursor.close()
        conn.close()
        scheduleOrderList = []
        for row in orders:
            scheduleOrderList.append({"ID": row[0],"ORDER_DETAIL_ID": row[1], "SCHEDULE_DELIVERY_DATE": row[2], "SCHEDULE_DELIVERY_DATE_FORMATTED": row[3], "DELIVERED_DATE": row[4], "IS_DELIVERED": row[5], "CHANGE_DELIVERY_DATE": row[6], "CREATED_DATE": row[7],
             "orderNo": row[8], "firstName": row[9], "lastName": row[10], "address": row[11], "city": row[12],"pincode": row[13],"contactNo": row[14], "emailId": row[15],"product": row[17],"subscription": row[18],"usId": row[19],"orderDetailStatus": row[16]})
        
    return scheduleOrderList

@app.post("/allScheduledOrders")
def getAllScheduleOrderInfoForAdmin():
    if request.is_json:
        conn = mysql.connector.connect(**config)
        cursor = conn.cursor()
        data = request.get_json()  # Get the JSON data
        parsedModel = json.loads(json.dumps(data))
        fromDate = parsedModel['fromDate'] + ' 00:00:00'
        toDate = parsedModel['toDate'] + ' 23:59:59'
        selectQuery = "select * from vw_order_schedules_info WHERE PAYMENT_STATUS='Completed' AND SCHEDULE_DELIVERY_DATE BETWEEN '" + fromDate +"' AND '" + toDate +"'"
        if parsedModel['isDelivered'] != '-1':
            selectQuery = selectQuery + "AND IS_DELIVERED = '" + parsedModel['isDelivered'] + "'"
        
        selectQuery = selectQuery + " ORDER BY SCHEDULE_DELIVERY_DATE ASC"
        cursor.execute(selectQuery)
        orders = cursor.fetchall()
        cursor.close()
        conn.close()
        orderList = []
        for row in orders:
            orderList.append({"id": row[0], "orderDetailId": row[1], "schedule_delivery_date": row[2], "schedule_delivery_date_formatted": row[3], "delivery_date": row[4] , "isDelivered": row[5] , "change_delivery_date": row[6] , "created_date": row[7] ,"order_no": row[8] ,"first_name": row[9] ,"last_name": row[10] ,"address": row[11] ,
                            "city": row[12] ,"pincode": row[13] ,"contact_no": row[14] ,"email_id": row[15] ,"status": row[16] ,"product": row[17] ,"subscription": row[18] ,"us_id": row[19] })
        
        return orderList

@app.post("/orderDetails")
def orderDetails():
    if request.is_json:
        conn = mysql.connector.connect(**config)
        cursor = conn.cursor()
        data = request.get_json()  # Get the JSON data
        parsedModel = json.loads(json.dumps(data))
        fromDate = parsedModel['fromDate'] + ' 00:00:00'
        toDate = parsedModel['toDate'] + ' 23:59:59'
        selectQuery = "SELECT orders_details.ID as OrderDetailId, orders_details.ORDER_ID, SUBSCRIPTION_DURATION, PRODUCT_UNIT,ORDER_NO,US_ID,CONCAT(FIRST_NAME, ' ', LAST_NAME) AS UserName,CONCAT(ADDRESS, ' ', CITY, ' ', PINCODE) AS CompleteAddress,CONTACT_NO,ORDERED_DATE,PRODUCT_NAME FROM orders_details join `orders` ON `orders_details`.`ORDER_ID` = `orders`.`ORDER_ID` JOIN `products` ON `orders_details`.`PRODUCT` = `products`.`ID` WHERE orders.PAYMENT_STATUS='Completed' AND ORDERED_DATE BETWEEN '" + fromDate +"' AND '" + toDate +"'"
        if parsedModel['userId'] != '-1':
            selectQuery = selectQuery + "AND US_ID = '" + parsedModel['userId'] + "'"
        
        selectQuery = selectQuery + " ORDER BY ORDERED_DATE ASC"
        cursor.execute(selectQuery)
        orders = cursor.fetchall()
        cursor.close()
        conn.close()
        orderList = []
        for row in orders:
            orderList.append({"OrderDetailId": row[0], "ORDER_ID": row[1], "SUBSCRIPTION_DURATION": row[2], "PRODUCT_UNIT": row[3], "ORDER_NO": row[4] , "US_ID": row[5] , "UserName": row[6] , "CompleteAddress": row[7] ,"CONTACT_NO": row[8] ,"ORDERED_DATE": row[9] ,"PRODUCT_NAME": row[10] })
        
        return orderList

@app.route("/carts", methods=['POST'])
def getAllCarts():
    if request.is_json:
        conn = mysql.connector.connect(**config)
        cursor = conn.cursor()
        data = request.get_json()  # Get the JSON data
        parsedModel = json.loads(json.dumps(data))
        selectQuery = "select * from cart_details WHERE us_id ='" + parsedModel['id'] +"'"
        cursor.execute(selectQuery)
        cartDetailsUser = cursor.fetchall()
        cursor.close()
        conn.close()
        cartUserDetails = []
        for row in cartDetailsUser:
            cartUserDetails.append({"id": row[0], "us_Id": row[1], "product": row[2], "subscription_duration": row[3], "createdDate": row[4], "isActive": row[4] })
        
        return cartUserDetails
    
    return "data is not in correct json format"

@app.route("/lastOrderPlaceDetails", methods=['POST'])
def lastOrderPlaceDetails():
    if request.is_json:
        conn = mysql.connector.connect(**config)
        cursor = conn.cursor()
        data = request.get_json()  # Get the JSON data
        parsedModel = json.loads(json.dumps(data))
        selectQuery = "SELECT * FROM orders WHERE US_ID ='" + parsedModel['userId'] +"' ORDER BY ORDERED_DATE DESC LIMIT 1"
        cursor.execute(selectQuery)
        lastOrderPlaceDetail = cursor.fetchall()
        cursor.close()
        conn.close()
        lastOrder = []
        for row in lastOrderPlaceDetail:
            lastOrder.append({"ORDER_ID": row[0], "ORDER_NO": row[1], "US_ID": row[2], "FIRST_NAME": row[3], "LAST_NAME": row[4], "ADDRESS": row[5], "CITY": row[6], "PINCODE": row[7], "CONTACT_NO": row[8], "EMAIL_ID": row[9], "NOTES": row[10], "ORDERED_DATE": row[11] })
        
        return lastOrder
    
    return "data is not in correct json format"

@app.route("/products")
def products():
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()
    selectQuery = "SELECT * FROM products WHERE IS_DELETED = 0 AND IS_ACTIVE = 1"
    cursor.execute(selectQuery)
    products = cursor.fetchall()
    cursor.close()
    conn.close()
    productList = []
    for row in products:
        productList.append({"ID": row[0], "PRODUCT_NAME": row[1], "PRODUCT_CODE": row[2], "PRODUCT_DESC": row[3], "PRODUCT_PRICE": row[4], "PRODUCT_STRIKETHROUGH_PRICE": row[5], "PRODUCT_IMAGE": row[6], "CREATED_DATE": row[7], "CREATED_BY": row[8], "IS_SUBSCRIPTION": row[11], "PRODUCT_UNIT": row[12] })
        
    return productList

@app.route("/loggedInUsers")
def loggedInUsers():
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()
    selectQuery = "SELECT users.ID, US_CONTACT_NO, US_IS_ADMIN, US_IS_ACTIVE, US_CREATED_DATE, DATE_FORMAT(US_CREATED_DATE, '%d %M %y') AS"
    selectQuery = selectQuery+ "`US_CREATED_DATE_FORMATTED`, otp.UPDATED_DATE AS `OTP_UPDATED_DATE`, DATE_FORMAT(otp.UPDATED_DATE, '%d %M %y') AS"
    selectQuery = selectQuery+ "`OTP_UPDATED_DATE_FORMATTED` FROM users JOIN otp ON otp.CONTACT_NO = users.US_CONTACT_NO " 
    selectQuery = selectQuery+ "WHERE US_IS_ACTIVE = 1 ORDER BY otp.UPDATED_DATE DESC"
    cursor.execute(selectQuery)
    loggedInUsers = cursor.fetchall()
    cursor.close()
    conn.close()
    loggedInUsersList = []
    for row in loggedInUsers:
        loggedInUsersList.append({"ID": row[0], "US_CONTACT_NO": row[1], "US_IS_ADMIN": row[2], "US_IS_ACTIVE": row[3], "US_CREATED_DATE": row[4], "US_CREATED_DATE_FORMATTED": row[5], "OTP_UPDATED_DATE": row[6], "OTP_UPDATED_DATE_FORMATTED": row[7] })
        
    return loggedInUsersList

@app.route("/orderPlacedUsers")
def orderPlacedUsers():
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()
    selectQuery = "SELECT US_ID,CONCAT(FIRST_NAME, ' ', LAST_NAME) AS UserName FROM orders_details join `orders` ON `orders_details`.`ORDER_ID` = `orders`.`ORDER_ID` "
    selectQuery = selectQuery+ " WHERE orders.PAYMENT_STATUS='Completed' GROUP BY US_ID, UserName ORDER BY UserName"
    cursor.execute(selectQuery)
    orderPlacedUsers = cursor.fetchall()
    cursor.close()
    conn.close()
    orderPlacedUsersList = []
    for row in orderPlacedUsers:
        orderPlacedUsersList.append({"userId": row[0], "userName": row[1] })
        
    return orderPlacedUsersList
    

@app.route("/retrieveAddresses", methods=['POST'])
def retrieveAddresses():
    if request.is_json:
        conn = mysql.connector.connect(**config)
        cursor = conn.cursor()
        data = request.get_json()  # Get the JSON data
        parsedModel = json.loads(json.dumps(data))
        selectQuery = "select * from addresses WHERE US_ID ='" + parsedModel['userId'] +"'"
        cursor.execute(selectQuery)
        addresses = cursor.fetchall()
        cursor.close()
        conn.close()
        userAddresses = []
        for row in addresses:
            userAddresses.append({"ID": row[0], "US_ID": row[1], "FULL_NAME": row[2], "CONTACT_NO": row[3], "EMAIL": row[4], "Line1": row[5], "Line2": row[6], "STATE": row[7], "CITY": row[8], "PIN_CODE": row[9], "TYPE": row[10], "IS_DEFAULT": row[11], "IS_ACTIVE": row[12], "IS_DELETED": row[13] })
        
        return userAddresses
    
    return "data is not in correct json format"

@app.route("/removeAddress", methods=['POST'])
def removeAddress():
    if request.is_json:
        conn = mysql.connector.connect(**config)
        cursor = conn.cursor()
        data = request.get_json()  # Get the JSON data
        parsedModel = json.loads(json.dumps(data))
        sql = "DELETE FROM addresses WHERE id ='" + parsedModel['id'] +"'"
        cursor.execute(sql)
        conn.commit()

        selectQuery = "select * from addresses WHERE US_ID ='" + parsedModel['userId'] +"'"
        cursor.execute(selectQuery)
        addresses = cursor.fetchall()
        cursor.close()
        conn.close()
        userAddresses = []
        for row in addresses:
            userAddresses.append({"ID": row[0], "US_ID": row[1], "FULL_NAME": row[2], "CONTACT_NO": row[3], "EMAIL": row[4], "Line1": row[5], "Line2": row[6], "STATE": row[7], "CITY": row[8], "PIN_CODE": row[9], "TYPE": row[10], "IS_DEFAULT": row[11], "IS_ACTIVE": row[12], "IS_DELETED": row[13] })
        
        return userAddresses
    
    return "data is not in correct json format"
    
@app.route("/deleteCart", methods=['POST'])
def deleteCartData():
    if request.is_json:
        conn = mysql.connector.connect(**config)
        cursor = conn.cursor()
        data = request.get_json()  # Get the JSON data
        parsedModel = json.loads(json.dumps(data))
        sql = "DELETE FROM cart_details WHERE id ='" + parsedModel['id'] +"'"
        cursor.execute(sql)
        conn.commit()

        selectQuery = "select * from cart_details WHERE us_id ='" + parsedModel['us_id'] +"'"
        cursor.execute(selectQuery)
        cartDetailsUser = cursor.fetchall()
        cursor.close()
        conn.close()
        cartUserDetails = []
        for row in cartDetailsUser:
            cartUserDetails.append({"id": row[0], "us_Id": row[1], "product": row[2], "subscription_duration": row[3], "createdDate": row[4], "isActive": row[4] })
        
        cursor.close()
        conn.close()
        return cartUserDetails
    
    return "data is not in correct json format"

@app.route("/addToCart", methods=['POST'])
def addToCart():
    if request.is_json:
        conn = mysql.connector.connect(**config)
        cursor = conn.cursor()
        data = request.get_json()  # Get the JSON data
        parsedModel = json.loads(json.dumps(data))
        new_cartId = str(uuid.uuid4())
        sql = "INSERT INTO cart_details (ID, US_ID, PRODUCT, SUBSCRIPTION_DURATION, CREATED_DATE,CREATED_BY,IS_ACTIVE) VALUES (%s, %s,%s, %s,%s, %s,%s)"
        val = (new_cartId, parsedModel['id'], parsedModel['boxSize'], parsedModel['subscription'],  datetime.datetime.now(), parsedModel['id'], 0)
        cursor.execute(sql, val)
        conn.commit()
        cursor.close()
        conn.close()
        return data
    
    return "data is not in correct json format"

@app.route("/updateDeliveryStatus", methods=['POST'])
def deliveryStatus():
    if request.is_json:
        conn = mysql.connector.connect(**config)
        cursor = conn.cursor()
        data = request.get_json()  # Get the JSON data
        parsedModel = json.loads(json.dumps(data))
        if int(parsedModel['isDelivered']):
            sql = "update order_schedule set IS_DELIVERED = '" + parsedModel['isDelivered'] + "',DELIVERED_DATE = '" + datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S') + "' where ID = '" + parsedModel['scheduleId'] + "'"
        else:
            sql = "update order_schedule set IS_DELIVERED = '" + parsedModel['isDelivered'] + "',DELIVERED_DATE = null where ID = '" + parsedModel['scheduleId'] + "'"
        cursor.execute(sql)
        conn.commit()
        cursor.close()
        conn.close()
        if int(parsedModel['isDelivered']):
            updateUserBasedOnDeliveryBoxCount(parsedModel['orderDetailId'], parsedModel['contactNo'])
        return data
    
    return "data is not in correct json format"

@app.route("/updateDeliveryDate", methods=['POST'])
def updateDeliveryDate():
    if request.is_json:
        conn = mysql.connector.connect(**config)
        cursor = conn.cursor()
        data = request.get_json()  # Get the JSON data
        parsedModel = json.loads(json.dumps(data))
        sql = "update order_schedule set SCHEDULE_DELIVERY_DATE = '" + parsedModel['deliveryDateChange'] + "', UPDATED_BY = '" + parsedModel['loggedInUserId'] + "', UPDATED_DATE = '" + datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S') + "' where id = '" + parsedModel['id'] + "'"
        cursor.execute(sql)
        conn.commit()
        cursor.close()
        conn.close()
        return data
    
    return "data is not in correct json format"

# Payment Section start

@app.route('/paymentOrderDetails', methods=['POST'])
def create_order():
    if request.is_json:
        data = request.get_json()  # Get the JSON data
        parsedModel = json.loads(json.dumps(data))
        order_data = {
            "amount": parsedModel['amount'] * 100,
            "currency": "INR"
        }
        razorpay_order = razorpay_client.order.create(data=order_data)
        return {"order_id": razorpay_order['id'], "amount": parsedModel['amount'] * 100}

@app.route('/success')
def payment_success():
    return render_template("success.html")  # Render success.html

@app.route('/verify', methods=['POST'])
def verify_signature():
    # Data from Razorpay Checkout
    payment_id = request.form.get("razorpay_payment_id")
    order_id = request.form.get("razorpay_order_id")
    signature = request.form.get("razorpay_signature")

    # Verify signature
    try:
        razorpay_client.utility.verify_payment_signature({
            "razorpay_order_id": order_id,
            "razorpay_payment_id": payment_id,
            "razorpay_signature": signature
        })
        return redirect('/success')  # Redirect to success page
    except razorpay.errors.SignatureVerificationError:
        return "Signature verification failed", 400

# Payment section end

def getOrderNo():
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()
    selectQuery = "SELECT COUNT(ORDER_ID) AS max FROM orders"
    cursor.execute(selectQuery)
    maxOrder = cursor.fetchone()
    maxOrder = maxOrder[0]+1
    cursor.close()
    conn.close()
    return "01"+datetime.datetime.today().strftime('%d%m%y') + str(maxOrder);

# Function to get the date of the coming specified weekday
def get_next_weekday(weekday):
    today = datetime.datetime.today()
    days_until_weekday = (weekday - today.weekday() + 7) % 7
    if days_until_weekday == 0:
        days_until_weekday = 7
    return today + datetime.timedelta(days=days_until_weekday)

def checkValidOtp(otpModel):
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()
    selectQuery = "select * from otp where CONTACT_NO='" + str(otpModel['contactNo']) + "' AND OTP ='" + str(otpModel['otp']) +"'"
    cursor.execute(selectQuery)
    otpObj = cursor.fetchone()
    cursor.close()
    conn.close()
    return otpObj

def insertUser(parsedModel, id):
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()
    isAdmin = 0
    if parsedModel['contactNo'] == '8975558450' or parsedModel['contactNo'] == '8275007669': #Hansraj_admin and Ganesh_admin
        isAdmin = 1
    sql = "INSERT INTO users (ID, US_FIRST_NAME, US_LAST_NAME, US_CONTACT_NO, US_EMAIL,US_GENDER,US_ADDRESS,US_PIN_CODE,US_IS_ADMIN,US_IS_ACTIVE,US_PASSWORD,US_CREATED_DATE,US_CREATED_BY,US_UPDATED_DATE,US_UPDATED_BY) VALUES (%s, %s,%s, %s,%s, %s,%s, %s,%s, %s,%s, %s,%s, %s,%s)"
    val = (id, "","", parsedModel['contactNo'], "", "", "","",isAdmin, 1,"", datetime.datetime.now(), "", datetime.datetime.now(), "")
    cursor.execute(sql, val)
    conn.commit()
    cursor.close()
    conn.close()

def updateUserBasedOnDeliveryBoxCount(orderDetailId, contactNo):
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()
    selectQuery = "select DATE_FORMAT(SCHEDULE_DELIVERY_DATE, '%d %M %y') AS deliveryDate,IS_DELIVERED from order_schedule where ORDER_DETAIL_ID='" + orderDetailId + "' and IS_CANCELLED=0 order by SCHEDULE_DELIVERY_DATE DESC"
    cursor.execute(selectQuery)
    totalScheduledBox = cursor.fetchall()
    totalDeliveredBoxCount = sum(1 for box in totalScheduledBox if box[1] == 1)
    cursor.close()
    conn.close()
    sendDeliveryBoxSMS(contactNo, len(totalScheduledBox), totalDeliveredBoxCount)
    if (len(totalScheduledBox) - 1) == totalDeliveredBoxCount:
        sendRenewalSMS(contactNo, totalScheduledBox[0][0])


def isLocalRequest():
    return any(local in request.host for local in ['127.0.0.1:5000', 'localhost:5000'])

def sendOTPSMS(contactNo, var1):
    if not isLocalRequest():
        conn = http.client.HTTPSConnection("control.msg91.com")
        payload = {
            "template_id": "67f7b7b5d6fc054cb9761a16",
            "short_url": "0",
            "recipients": [
            {
                "mobiles": "91"+contactNo,
                "var1": var1
            }
            ]
        }

        headers = {
            'authkey': "444699A6sKkuDDD67f677bbP1",
            'accept': "application/json",
            'content-type': "application/json"
        }

        conn.request("POST", "/api/v5/flow", json.dumps(payload), headers)

        res = conn.getresponse()
        data = res.read()
        # print(data.decode("utf-8"))

def sendWelcomeSMS(contactNo):
    if not isLocalRequest():
        conn = http.client.HTTPSConnection("control.msg91.com")
        payload = {
            "template_id": "692527e763e10c2fb76e5676", 
            "short_url": "1 (On) or 0 (Off)",
            "short_url_expiry": "Seconds (Optional)",
            "realTimeResponse": "1 (Optional)", 
            "recipients": [
            {
                "mobiles": "91"+contactNo
            }
            ]
        }

        headers = {
            'authkey': "444699A6sKkuDDD67f677bbP1",
            'accept': "application/json",
            'content-type': "application/json"
        }

        conn.request("POST", "/api/v5/flow", json.dumps(payload), headers)

        res = conn.getresponse()
        data = res.read()

def sendRenewalSMS(contactNo, lastScheduledBoxDate):
    if not isLocalRequest():
        conn = http.client.HTTPSConnection("control.msg91.com")
        payload = {
            "template_id": "69206cb049891d7b3b144bd8", 
            "short_url": "1 (On) or 0 (Off)",
            "short_url_expiry": "Seconds (Optional)",
            "realTimeResponse": "1 (Optional)", 
            "recipients": [
            {
                "mobiles": "91"+contactNo,
                "lastBoxDeliveryDate": lastScheduledBoxDate
            }
            ]
        }

        headers = {
            'authkey': "444699A6sKkuDDD67f677bbP1",
            'accept': "application/json",
            'content-type': "application/json"
        }

        conn.request("POST", "/api/v5/flow", json.dumps(payload), headers)

        res = conn.getresponse()
        data = res.read()

def sendDeliveryBoxSMS(contactNo, totalScheduledBox, totalDeliveredBox):
    if not isLocalRequest():
        conn = http.client.HTTPSConnection("control.msg91.com")
        payload = {
            "template_id": "69206bf05ff34e2cdb2cfbf6", 
            "short_url": "1 (On) or 0 (Off)",
            "short_url_expiry": "Seconds (Optional)",
            "realTimeResponse": "1 (Optional)", 
            "recipients": [
            {
                "mobiles": "91"+contactNo,
                "deliveredBox": totalDeliveredBox,
                "totalBox": totalScheduledBox
            }
            ]
        }

        headers = {
            'authkey': "444699A6sKkuDDD67f677bbP1",
            'accept': "application/json",
            'content-type': "application/json"
        }

        conn.request("POST", "/api/v5/flow", json.dumps(payload), headers)

        res = conn.getresponse()
        data = res.read()

def sendOrderConfirmationSMS(contactNo, orderno, orderamount):
    if not isLocalRequest():
        conn = http.client.HTTPSConnection("control.msg91.com")
        payload = {
            "template_id": "69201087b9a4e35398120ac2", 
            "short_url": "1 (On) or 0 (Off)",
            "short_url_expiry": "Seconds (Optional)",
            "realTimeResponse": "1 (Optional)", 
            "recipients": [
            {
                "mobiles": "91"+contactNo,
                "orderamount": orderamount,
                "orderno": orderno
            }
            ]
        }

        headers = {
            'authkey': "444699A6sKkuDDD67f677bbP1",
            'accept': "application/json",
            'content-type': "application/json"
        }

        conn.request("POST", "/api/v5/flow", json.dumps(payload), headers)

        res = conn.getresponse()
        data = res.read()
    
def checkIfUserAlreadyExist(parsedModel):
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()
    selectQuery = "select * from users where US_CONTACT_NO='" + str(parsedModel['contactNo']) + "'"
    cursor.execute(selectQuery)
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    
    return user

def checkIfContactNoAlreadyExistsInOTP(parsedModel):
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()
    selectQuery = "select * from otp where CONTACT_NO = '" +str(parsedModel['contactNo']) + "'"
    cursor.execute(selectQuery)
    OTPDetails = cursor.fetchone()
    cursor.close()
    conn.close()
    
    return OTPDetails

def loadUser(id):
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()
    selectQuery = "select * from users where ID='" + id + "'"
    cursor.execute(selectQuery)
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    
    return user

def deleteCartItems(id):
    conn = mysql.connector.connect(**config)
    sqlQuery = "delete from cart_details where US_ID  = '" + id + "'"
    cursor = conn.cursor()
    cursor.execute(sqlQuery)
    conn.commit()
    cursor.close()
    conn.close()

def addPaymentDetails(parsedModel):
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()
    sql = "INSERT INTO payment_details (ID, STATUS, ORDER_ID, RZP_ORDER_ID, RZP_PAYMENT_ID, RZP_SIGNATURE, CODE, DESCRIPTION, REASON, SOURCE, STEP, CREATED_DATE) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
    val = (str(uuid.uuid4()), parsedModel['paymentStatus'], parsedModel['orderId'], parsedModel['rzpOrderId'], parsedModel['rzpPaymentId'], parsedModel['rzpSignature'], parsedModel['code'], parsedModel['description'], parsedModel['reason'], parsedModel['source'], parsedModel['step'], datetime.datetime.now())
    cursor.execute(sql, val)
    conn.commit()
    cursor.close()
    conn.close()

def addSchedulesOld(orderDetailId, boxSize, userId):
    counter = 0
    if boxSize == "30":
        counter = 6
    elif boxSize == "7":
        counter = 3
    else:
        counter = 12

    # Get the dates of the coming Monday, Wednesday, and Friday
    coming_monday = get_next_weekday(0)  # Monday
    coming_wednesday = get_next_weekday(2)  # Wednesday
    coming_friday = get_next_weekday(4)  # Friday
    
    for boxCount in range(0, counter):
        scheduleId = str(uuid.uuid4())
        if boxCount == 0:
            nextDeliveryDate = coming_monday
        elif boxCount == 1:
            nextDeliveryDate = coming_wednesday
        else:
            nextDeliveryDate = coming_friday
        conn = mysql.connector.connect(**config)
        cursor = conn.cursor()
        sqlQuery = "INSERT INTO order_schedule (ID,ORDER_DETAIL_ID,SCHEDULE_DELIVERY_DATE, DELIVERED_DATE, IS_DELIVERED, IS_CANCELLED, CHANGE_DELIVERY_DATE, CREATED_DATE, CREATED_BY) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)"
        values = (scheduleId, orderDetailId, nextDeliveryDate, datetime.datetime.now(),0,0,datetime.datetime.now(),datetime.datetime.now(), userId)
        cursor.execute(sqlQuery, values)
        conn.commit()
        cursor.close()
        conn.close()

def getMWFDates(toDays):
    today = datetime.datetime.today()
    mwf_dates = []
    for i in range(1, toDays):
        date = today + datetime.timedelta(days=i)
        if date.weekday() in [0,2,4]:
            mwf_dates.append(date)
    return mwf_dates

def addSchedules(orderDetailId, boxSize, userId):
    toDays = 0
    maxBoxex = 0
    if boxSize == "30":
        toDays = 31
        maxBoxex =12
    elif boxSize == "7":
        toDays = 8
        maxBoxex = 3
    else:
        toDays = 12

    scheduleDates = getMWFDates(toDays)

    for index, scheduleDate in enumerate(scheduleDates):
        if (index < maxBoxex):
            scheduleId = str(uuid.uuid4())
            conn = mysql.connector.connect(**config)
            cursor = conn.cursor()
            sqlQuery = "INSERT INTO order_schedule (ID,ORDER_DETAIL_ID,SCHEDULE_DELIVERY_DATE, DELIVERED_DATE, IS_DELIVERED, IS_CANCELLED, CHANGE_DELIVERY_DATE, CREATED_DATE, CREATED_BY) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)"
            values = (scheduleId, orderDetailId, scheduleDate, None,0,0,None,datetime.datetime.now(), userId)
            cursor.execute(sqlQuery, values)
            conn.commit()
            cursor.close()
            conn.close()


if __name__ == "__main__":
    app.run()