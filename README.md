# Restaurant System (RS)

Ko'p restoranlar uchun zamonaviy menyu va buyurtma boshqaruv tizimi.

## Rollar

| Rol | Login | Parol | Imkoniyatlar |
|-----|-------|-------|--------------|
| **Direktor** | director1 | demo1234 | Menyu, stollar, oshpazlar, buyurtmalar, analitika |
| **Oshpaz** | oshpaz1 | demo1234 | Oshxona ekrani, buyurtma holati |
| **Mijoz** | mijoz1 | demo1234 | Menyu, savatcha, buyurtma, sharh |
| **Superadmin** | admin | admin1234 | Django admin panel |

## O'rnatish

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

Sayt: http://127.0.0.1:8000/

## Asosiy funksiyalar

### Direktor (Admin)
- Restoran yaratish va sozlash
- Menyu boshqaruvi (kategoriyalar, taomlar, rasmlar)
- Stollar va QR kodlar
- Oshpazlarni biriktirish
- Buyurtmalarni boshqarish
- Promo kodlar va aksiyalar
- Analitika va hisobotlar

### Oshpaz
- Oshxona displey ekrani
- Buyurtmalarni ko'rish (avto-yangilanish 30s)
- Har bir taom holatini yangilash
- Buyurtma holatini boshqarish

### Mijoz
- Restoranlar ro'yxati va qidiruv
- Interaktiv menyu (qidiruv, filtrlar)
- Savatcha va buyurtma
- Buyurtma kuzatuvi (real vaqt)
- Sevimli taomlar
- Sharh va reyting
- Stol bron qilish
- QR kod orqali stol buyurtmasi

## Qo'shimcha

- Ko'p restoran (multi-tenant) arxitekturasi
- Session-based savatcha
- Bildirishnomalar tizimi
- Responsive dizayn (mobil qurilmalar)
- Zamonaviy UI/UX (Plus Jakarta Sans, gradientlar, animatsiyalar)
