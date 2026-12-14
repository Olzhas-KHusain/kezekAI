from uuid import uuid4
from test_owner import API, owner
from test_reserve import create_team

def test_eight_character_passwords(client):
    email=uuid4().hex+"@example.com"
    data=dict(name="Тест",email=email,password="Aa12345")
    assert client.post(API+"/auth/register",json=data).status_code==422
    assert client.post(API+"/auth/register",json=data|{"password":"Aa123456"}).status_code==201
    assert client.post(API+"/auth/token",json={"email":email,"password":"Aa123456"}).is_success
    admin,_=owner(password="Aa123456")
    assert admin.get(API+"/admin/business").is_success
    a,_,service,_=create_team()
    employee=dict(name="Асқар",email=uuid4().hex+"@example.com",temporary_password="Aa123456",service_ids=[service["id"]])
    assert a.post(API+"/admin/team",json=employee).status_code==201

def test_owner_city_directory(client):
    rows=client.get(API+"/public/directory").json()["cities"]
    assert len(rows)==90
    assert len({r["id"] for r in rows})==90
    assert next(r for r in rows if r["id"]==2)["name"]=="Алматы"
    assert all(r["region"] and not r["region"].isdigit() for r in rows)
