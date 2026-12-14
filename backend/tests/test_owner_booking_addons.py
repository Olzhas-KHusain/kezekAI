from test_reserve import API, create_team, payload, post

def test_owner_booking_zero_time_addons():
    admin, slug, service, team = create_team("barbershop")
    changed = dict(name="Стрижка",price_kzt=5000,duration_minutes=45,addons=[
        dict(name="Уход",price_kzt=1000,duration_minutes=0),
        dict(name="Предпочтение",price_kzt=0,duration_minutes=0)])
    response=admin.put(API+"/admin/services/"+service["id"],json=changed)
    assert response.status_code==200
    service=response.json()
    result=post(admin,payload(admin,slug,service,False))
    assert result.status_code==201
    booking=result.json()
    assert booking["total_price_kzt"]==6000
    assert booking["duration_minutes"]==45
    assert len(admin.get(API+"/bookings/mine").json())==1
    other,slug2,s2,_=create_team("barbershop")
    assert post(admin,payload(other,slug2,s2,False)).status_code==403
    assert post(other,None,path="/bookings/"+booking["id"]+"/cancel").status_code==404
    assert post(team[0][1],payload(admin,slug,service,False)).status_code==403
    assert post(admin,None,path="/bookings/"+booking["id"]+"/cancel").is_success
    assert admin.put(API+"/admin/services/"+service["id"],json=changed|{"addons":[dict(name="Bad",price_kzt=1,duration_minutes=-1)]}).status_code==422
