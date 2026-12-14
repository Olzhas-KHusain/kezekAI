from app.config import settings
from test_owner import API, owner

def test_normal_registration_has_no_invented_services(client, monkeypatch):
    monkeypatch.setattr(settings, "app_env", "development")
    templates=client.get(API+"/public/templates").json()
    assert all(t["services"]==[] for t in templates)
    admin,_=owner(template="car_wash")
    assert admin.get(API+"/admin/services").json()==[]
    assert admin.post(API+"/admin/business/publish").status_code==409
