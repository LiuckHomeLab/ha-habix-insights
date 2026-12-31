import datetime as dt, pathlib, sys, types
ROOT=pathlib.Path(__file__).parents[1]; sys.path.insert(0,str(ROOT/'custom_components'))
pkg=types.ModuleType('habix_insights'); pkg.__path__=[str(ROOT/'custom_components/habix_insights')]; sys.modules.setdefault('habix_insights',pkg)
from habix_insights.cold_radiators import ColdRadiatorTracker, alert_text
T0=dt.datetime(2026,12,31,5,30)
def zone(temp,active=True): return [{'id':'climate.camera','name':'Camera','active':active,'current':temp}]
def test_avviso_dopo_60_minuti_zone_non_salite_una_volta():
 t=ColdRadiatorTracker(); assert t.observe(T0,False,zone(19.3)) is None
 assert t.observe(T0+dt.timedelta(minutes=3),True,zone(19.3)) is None
 for m in range(13,64,10): assert t.observe(T0+dt.timedelta(minutes=m),True,zone(19.0)) is None
 alert=t.observe(T0+dt.timedelta(minutes=64),True,zone(18.8)); assert alert and alert['minutes']==61
 assert t.observe(T0+dt.timedelta(minutes=70),True,zone(18.8)) is None
 title,msg=alert_text(alert); assert title.startswith('⚠️'); assert 'Camera 18,8 °C' in msg
def test_nessun_avviso_startup_gia_attivo_o_zone_salite():
 t=ColdRadiatorTracker(); t.observe(T0,None,zone(19))
 assert t.observe(T0+dt.timedelta(minutes=90),True,zone(18)) is None
 t=ColdRadiatorTracker(); t.observe(T0,False,zone(19)); t.observe(T0+dt.timedelta(minutes=1),True,zone(19))
 for m in range(11,71,10): assert t.observe(T0+dt.timedelta(minutes=m),True,zone(19.4)) is None
def test_gap_e_spegnimento_azzerano_episodio():
 t=ColdRadiatorTracker(); t.observe(T0,False,zone(19)); t.observe(T0+dt.timedelta(minutes=1),True,zone(19))
 assert t.observe(T0+dt.timedelta(minutes=40),True,zone(18)) is None
 assert t.observe(T0+dt.timedelta(minutes=100),True,zone(18)) is None
