from app import app
from models import db, User, Product
from werkzeug.security import generate_password_hash

def init_db():
    with app.app_context():
        db.create_all()
        
        # Check if admin already exists
        if not User.query.filter_by(username='admin').first():
            admin = User(
                username='admin',
                password=generate_password_hash('password', method='pbkdf2:sha256'),
                is_admin=True
            )
            db.session.add(admin)
            
        # Add sample products
        if Product.query.count() == 0:
            products = [
                Product(name='กระเป๋าผ้าแคนวาส Glofy', description='กระเป๋าผ้าแคนวาสคุณภาพดี สไตล์มินิมอล เหมาะสำหรับใช้ในชีวิตประจำวัน จุของได้เยอะ ทนทาน', price=250.00, is_recommended=True, image_url='https://images.unsplash.com/photo-1597405230869-d918a2305ae9?auto=format&fit=crop&q=80&w=800'),
                Product(name='แก้วน้ำเก็บความเย็น', description='แก้วสแตนเลสเก็บความเย็นหรือความร้อนได้นาน 8 ชั่วโมง ดีไซน์เรียบหรู พกพาสะดวก', price=390.00, is_recommended=True, image_url='https://images.unsplash.com/photo-1610824352934-c10d87b700cc?auto=format&fit=crop&q=80&w=800'),
                Product(name='สมุดโน้ตปกหนัง', description='สมุดโน้ตปกหนังเทียม คลาสสิก กระดาษถนอมสายตา เขียนสบาย ไม่ซึม เหมาะสำหรับจดบันทึกเรื่องราวต่างๆ', price=150.00, is_recommended=False, image_url='https://images.unsplash.com/photo-1544816155-12df9643f363?auto=format&fit=crop&q=80&w=800'),
                Product(name='ไฟแต่งห้อง LED', description='ไฟประดับห้อง LED เปลี่ยนสีได้ผ่านรีโมท สร้างบรรยากาศห้องให้น่าอยู่ ปลอดภัย ใช้งานง่าย', price=450.00, is_recommended=True, image_url='https://images.unsplash.com/photo-1550989460-0adf9ea622e2?auto=format&fit=crop&q=80&w=800'),
                Product(name='ผ้าห่มขนแกะนุ่มพิเศษ', description='ผ้าห่มขนแกะสังเคราะห์ นุ่มฟู อุ่นสบาย น้ำหนักเบา ซักเครื่องได้ ไม่เป็นขุย', price=590.00, is_recommended=False, image_url='https://images.unsplash.com/photo-1580211833549-14a0fc8433ec?auto=format&fit=crop&q=80&w=800')
            ]
            for p in products:
                db.session.add(p)
                
        db.session.commit()
        print("Database initialized successfully!")

if __name__ == '__main__':
    init_db()
