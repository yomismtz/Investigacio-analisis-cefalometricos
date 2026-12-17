from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Callable

APP_VERSION = "0.13.2 Classic · Clinical Audit"


def vec(a,b): return (b[0]-a[0], b[1]-a[1])
def dot(a,b): return a[0]*b[0]+a[1]*b[1]
def norm(v): return math.hypot(v[0],v[1])
def unit(v):
    n=norm(v)
    if n < 1e-9: raise ValueError("segmento degenerado")
    return (v[0]/n,v[1]/n)
def dist(a,b): return norm(vec(a,b))
def angle_between(v1,v2):
    u1,u2=unit(v1),unit(v2)
    c=max(-1.0,min(1.0,dot(u1,u2)))
    return math.degrees(math.acos(c))
def angle3(a,b,c): return angle_between(vec(b,a),vec(b,c))
def acute_lines(a,b,c,d):
    x=angle_between(vec(a,b),vec(c,d)); return min(x,180-x)
def obtuse_lines(a,b,c,d): return 180-acute_lines(a,b,c,d)
def directed_lines(a,b,c,d): return angle_between(vec(a,b),vec(c,d))
def signed_straight_deviation(a,b,c,anterior):
    # 0° = three points collinear. Positive when middle point lies anterior to the outer-point line.
    magnitude=180.0-angle3(a,b,c)
    side=signed_point_line(b,a,c,anterior)
    if abs(side)<1e-9: return 0.0
    return magnitude if side>0 else -magnitude
def project(q,a,b):
    ab=vec(a,b); den=dot(ab,ab)
    if den < 1e-9: raise ValueError("línea degenerada")
    t=dot(vec(a,q),ab)/den
    return (a[0]+t*ab[0],a[1]+t*ab[1])
def rotate(v,deg):
    r=math.radians(deg); c,s=math.cos(r),math.sin(r)
    return (v[0]*c-v[1]*s,v[0]*s+v[1]*c)
def oriented_axis(v, anterior):
    u=unit(v); ant=unit(anterior)
    return u if dot(u,ant)>=0 else (-u[0],-u[1])
def signed_point_line(q,a,b,anterior):
    pr=project(q,a,b); t=unit(vec(a,b)); n=(-t[1],t[0]); ant=unit(anterior)
    if dot(n,ant)<0: n=(-n[0],-n[1])
    return dot(vec(pr,q),n)
def line_distance(q,a,b): return abs(signed_point_line(q,a,b,(1,0)))

def hp_axes(points, anterior):
    sn=unit(vec(points['S'],points['N']))
    fh=oriented_axis(vec(points['Po'],points['Or']), anterior)
    c1,c2=unit(rotate(sn,7.0)),unit(rotate(sn,-7.0))
    h=c1 if dot(oriented_axis(c1, anterior),fh)>=dot(oriented_axis(c2, anterior),fh) else c2
    h=oriented_axis(h, anterior)
    v=(-h[1],h[0])
    if 'Me' in points and dot(v,vec(points['N'],points['Me']))<0: v=(-v[0],-v[1])
    return h,v

def least_squares_line_center(lines):
    aa=ab=bb=ac=bc=0.0; ns=[]
    for p1,p2 in lines:
        dx,dy=vec(p1,p2); m=math.hypot(dx,dy)
        if m<1e-9: raise ValueError("plano degenerado")
        a,b=-dy/m,dx/m; c=-(a*p1[0]+b*p1[1]); ns.append((a,b,c))
        aa+=a*a; ab+=a*b; bb+=b*b; ac+=a*c; bc+=b*c
    det=aa*bb-ab*ab
    if abs(det)<1e-9: raise ValueError("planos casi paralelos")
    x=(-ac*bb+ab*bc)/det; y=(-aa*bc+ab*ac)/det
    rms=math.sqrt(sum((a*x+b*y+c)**2 for a,b,c in ns)/len(ns))
    return (x,y),rms

@dataclass(frozen=True)
class Measurement:
    analysis: str
    name: str
    kind: str
    pts: tuple[str,...]
    ref: str=""
    lo: float|None=None
    hi: float|None=None
    unit: str="°"
    source: str=""

MEASUREMENTS:list[Measurement]=[]
def add(a,n,k,p,ref="",lo=None,hi=None,unit="°",source=""):
    MEASUREMENTS.append(Measurement(a,n,k,tuple(p),ref,lo,hi,unit,source))

# Primary analyses
add('Steiner','SNA','angle3',['S','N','A'],'82° ±2°',80,84,source='Steiner 1953')
add('Steiner','SNB','angle3',['S','N','B'],'80° ±2°',78,82,source='Steiner 1953')
add('Steiner','ANB','anb',['S','N','A','B'],'2° ±2°',0,4,source='Steiner 1953')
add('Steiner','SN–GoGn','acute',['S','N','Go','Gn'],'32° ±4°',28,36,source='Steiner 1953')
add('Steiner','U1–SN','obtuse',['U1i','U1a','S','N'],'103° ±4°',99,107,source='Steiner 1953')
add('Steiner','U1–NA (°)','acute',['U1i','U1a','N','A'],'22° ±6°',16,28,source='Steiner 1953')
add('Steiner','L1–NB (°)','acute',['L1i','L1a','N','B'],'25° ±4°',21,29,source='Steiner 1953')
add('Steiner','Ángulo interincisal','obtuse',['U1i','U1a','L1i','L1a'],'131° ±4°',127,135,source='Steiner 1953')
add('Steiner','Plano oclusal–SN','acute',['OcP','OcA','S','N'],'14° ±3°',11,17,source='Steiner 1953')
add('Steiner','U1–NA (mm)','signed_line',['U1i','N','A'],'4 mm aprox.',unit='mm',source='Steiner 1953')
add('Steiner','L1–NB (mm)','signed_line',['L1i','N','B'],'4 mm aprox.',unit='mm',source='Steiner 1953')
add('Steiner','Pog a NB','signed_line',['Pg','N','B'],'mm',unit='mm',source='Steiner 1953')
add('Steiner','Labio superior a línea S','sline',['Ls','SLineN','PgS'],'0 ±2 mm',-2,2,'mm','Steiner soft tissue')
add('Steiner','Labio inferior a línea S','sline',['Li','SLineN','PgS'],'0 ±2 mm',-2,2,'mm','Steiner soft tissue')

add('Downs','Ángulo facial FH/N–Pg','directed',['Po','Or','N','Pg'],'87.8° ±3.6°',84.2,91.4,source='Downs 1948')
add('Downs','Plano mandibular Go–Gn/FH','acute',['Go','Gn','Po','Or'],'21.9° ±3.2°',18.7,25.1,source='Downs 1948')
add('Downs','Eje Y S–Gn/FH','acute',['S','Gn','Po','Or'],'59.4° ±3.8°',55.6,63.2,source='Downs 1948')
add('Downs','Plano oclusal/FH','acute',['OcP','OcA','Po','Or'],'9.3° ±3.8°',5.5,13.1,source='Downs 1948')
add('Downs','L1/plano oclusal','obtuse',['L1i','L1a','OcP','OcA'],'104.5° ±3.5°',101,108,source='Downs equivalent geometry')
add('Downs','L1/plano mandibular','directed',['L1i','L1a','Go','Me'],'91.4° ±3.8°',87.6,95.2,source='Downs 1948')
add('Downs','U1 a A–Pg','signed_line',['U1i','A','Pg'],'lineal; interpretar con referencia adoptada',unit='mm',source='Downs 1948')

add('Tweed','FMA','acute',['Po','Or','Go','Me'],'25° ±4°',21,29,source='Tweed 1969')
add('Tweed','FMIA','acute',['Po','Or','L1i','L1a'],'65° ±5°',60,70,source='Tweed 1969')
add('Tweed','IMPA','directed',['L1i','L1a','Go','Me'],'90° ±5°',85,95,source='Tweed 1969')

add('Ricketts','Eje facial Ba-N / Pt-Gn','directed',['Ba','N','Pt','Gn'],'90° ±3.5°',86.5,93.5,source='Ricketts 1960')
add('Ricketts','Profundidad facial FH/N-Pg','directed',['Po','Or','N','Pg'],'dependiente de edad',source='Ricketts 1960')
add('Ricketts','Profundidad maxilar FH/N-A','directed',['Po','Or','N','A'],'dependiente de edad',source='Ricketts 1960')
add('Ricketts','Convexidad A a N-Pg','signed_line',['A','N','Pg'],'mm · signo anatómico',unit='mm',source='Ricketts 1960')
add('Ricketts','U1 a A-Pg','signed_line',['U1i','A','Pg'],'mm · signo anatómico',unit='mm',source='Ricketts 1960')
add('Ricketts','L1 a A-Pg','signed_line',['L1i','A','Pg'],'mm · signo anatómico',unit='mm',source='Ricketts 1960')

add('Björk–Jarabak','Ángulo silla N-S-Ar','angle3',['N','S','Ar'],'123° aprox.',source='Björk/Jarabak')
add('Björk–Jarabak','Ángulo articular S-Ar-Go','angle3',['S','Ar','Go'],'143° aprox.',source='Björk/Jarabak')
add('Björk–Jarabak','Ángulo gonial Ar-Go-Me','angle3',['Ar','Go','Me'],'130° ±7°',123,137,source='Björk/Jarabak')
add('Björk–Jarabak','S-Go altura facial posterior','distance',['S','Go'],'mm',unit='mm',source='Jarabak')
add('Björk–Jarabak','N-Me altura facial anterior','distance',['N','Me'],'mm',unit='mm',source='Jarabak')
add('Björk–Jarabak','S-Go/N-Me','ratio',['S','Go','N','Me'],'%',unit='%',source='Jarabak')

add('McNamara','A a N-perpendicular','nperp',['A','N','Po','Or'],'mm · signo anterior/posterior',unit='mm',source='McNamara 1984')
add('McNamara','Pogonion a N-perpendicular','nperp',['Pg','N','Po','Or'],'mm · signo anterior/posterior',unit='mm',source='McNamara 1984')
add('McNamara','Co-A','distance',['Co','A'],'depende de edad/sexo',unit='mm',source='McNamara 1984')
add('McNamara','Co-Gn','distance',['Co','Gn'],'depende de edad/sexo',unit='mm',source='McNamara 1984')
add('McNamara','Co-Gn − Co-A','diffdist',['Co','Gn','A'],'mm',unit='mm',source='McNamara 1984')
add('McNamara','ANS-Me','distance',['ANS','Me'],'depende de edad/sexo',unit='mm',source='McNamara 1984')
add('McNamara','FH/Go-Me','acute',['Po','Or','Go','Me'],'plano mandibular',source='McNamara 1984')
add('McNamara','Vía aérea superior','distance',['AirSupA','AirSupP'],'2D descriptiva',unit='mm',source='McNamara 1984')
add('McNamara','Vía aérea inferior','distance',['AirInfA','AirInfP'],'2D descriptiva',unit='mm',source='McNamara 1984')

add('Wits','AO–BO','wits',['A','B','OcP','OcA'],'♀≈0 mm · ♂ BO ~1 mm anterior; signo orientado',unit='mm',source='Jacobson 1975')

add('Holdaway','Labio inferior a línea H','signed_line',['Li','PgS','Ls'],'mm',unit='mm',source='Holdaway 1983/1984')
add('Holdaway','Espesor mentón Pg-Pg\'','distance',['Pg','PgS'],'mm',unit='mm',source='Holdaway 1983/1984')
add('Holdaway','Ángulo H N\'-Pg\' / Pg\'-Ls','acute',['NS','PgS','PgS','Ls'],'°',source='Holdaway 1983/1984')
add('Holdaway','Ángulo facial tejidos blandos FH/N\'-Pg\'','directed',['Po','Or','NS','PgS'],'°',source='Holdaway 1983/1984')

add('Powell','Nasofrontal','angle3',['GS','NS','Pr'],'115°–130°',115,130,source='Powell & Humphreys 1984')
add('Powell','Nasofacial','acute',['GS','PgS','NS','Pr'],'30°–40°',30,40,source='Powell & Humphreys 1984')
add('Powell','Nasomental','angle3',['NS','Pr','PgS'],'120°–132°',120,132,source='Powell & Humphreys 1984')
add('Powell','Mentocervical','directed',['GS','PgS','C','MeS'],'80°–95°',80,95,source='Powell & Humphreys 1984')

# Burstone COGS
add('Burstone COGS','Ar-Ptm // HP','hp_along_pair',['Ar','Ptm'],'sexo/población',unit='mm',source='Burstone et al. 1978')
add('Burstone COGS','Ptm-N // HP','hp_along_pair',['Ptm','N'],'sexo/población',unit='mm',source='Burstone et al. 1978')
add('Burstone COGS','Convexidad N-A-Pg','straight_dev',['N','A','Pg'],'sexo/población',source='Burstone et al. 1978')
add('Burstone COGS','N-A // HP','hp_along_pair',['N','A'],'sexo/población',unit='mm',source='Burstone et al. 1978')
add('Burstone COGS','N-B // HP','hp_along_pair',['N','B'],'sexo/población',unit='mm',source='Burstone et al. 1978')
add('Burstone COGS','N-Pg // HP','hp_along_pair',['N','Pg'],'sexo/población',unit='mm',source='Burstone et al. 1978')
add('Burstone COGS','N-ANS ⟂ HP','hp_perp_pair',['N','ANS'],'sexo/población',unit='mm',source='Burstone et al. 1978')
add('Burstone COGS','ANS-Gn ⟂ HP','hp_perp_pair',['ANS','Gn'],'sexo/población',unit='mm',source='Burstone et al. 1978')
add('Burstone COGS','PNS-N ⟂ HP','hp_perp_pair',['PNS','N'],'sexo/población',unit='mm',source='Burstone et al. 1978')
add('Burstone COGS','MP-HP','hp_line_angle',['Go','Me'],'sexo/población',source='Burstone et al. 1978')
add('Burstone COGS','U1-NF altura','point_to_line',['U1i','PNS','ANS'],'sexo/población',unit='mm',source='Burstone et al. 1978')
add('Burstone COGS','L1-MP altura','point_to_line',['L1i','Go','Me'],'sexo/población',unit='mm',source='Burstone et al. 1978')
add('Burstone COGS','PNS-ANS //HP','hp_along_pair',['PNS','ANS'],'descriptivo; sin norma no verificada',unit='mm',source='Burstone et al. 1978')
add('Burstone COGS','Ar-Go','distance',['Ar','Go'],'sexo/población',unit='mm',source='Burstone et al. 1978')
add('Burstone COGS','Go-Pg','distance',['Go','Pg'],'sexo/población',unit='mm',source='Burstone et al. 1978')
add('Burstone COGS','Ar-Go-Gn','angle3',['Ar','Go','Gn'],'sexo/población',source='Burstone et al. 1978')
add('Burstone COGS','OP-HP','hp_line_angle',['OcP','OcA'],'sexo/población',source='Burstone et al. 1978')
add('Burstone COGS','A-B / OP','signed_chain',['A','B','OcP','OcA'],'sexo/población',unit='mm',source='Burstone et al. 1978')
add('Burstone COGS','U1-NF ángulo','directed',['U1i','U1a','PNS','ANS'],'sexo/población',source='Burstone et al. 1978')
add('Burstone COGS','L1-MP ángulo','directed',['L1i','L1a','Go','Me'],'sexo/población',source='Burstone et al. 1978')

# Legan-Burstone soft tissue
add('Legan–Burstone','Convexidad facial G\'-Sn-Pg\'','straight_dev',['GS','Sn','PgS'],'12° ±4°',8,16,source='Legan & Burstone 1980')
add('Legan–Burstone','Prognatismo maxilar G\'-Sn //HP','hp_along_pair',['GS','Sn'],'6 ±3 mm',3,9,'mm','Legan & Burstone 1980')
add('Legan–Burstone','Prognatismo mandibular G\'-Pg\' //HP','hp_along_pair',['GS','PgS'],'0 ±4 mm',-4,4,'mm','Legan & Burstone 1980')
add('Legan–Burstone','G\'-Sn / Sn-Me\'','ratio_decimal',['GS','Sn','Sn','MeS'],'1.0 descriptivo',unit='ratio',source='Legan & Burstone 1980')
add('Legan–Burstone','Ángulo cara-garganta Sn-Gn\'-C','angle3',['Sn','GnS','C'],'100° ±7°',93,107,source='Legan & Burstone 1980')
add('Legan–Burstone','Sn-Gn\' / C-Gn\'','ratio_decimal',['Sn','GnS','C','GnS'],'1.2 descriptivo',unit='ratio',source='Legan & Burstone 1980')
add('Legan–Burstone','Nasolabial Cm-Sn-Ls','angle3',['Cm','Sn','Ls'],'102° ±8°',94,110,source='Legan & Burstone 1980')
add('Legan–Burstone','Labio superior a Sn-Pg\'','signed_line',['Ls','Sn','PgS'],'3 ±1 mm',2,4,'mm','Legan & Burstone 1980')
add('Legan–Burstone','Labio inferior a Sn-Pg\'','signed_line',['Li','Sn','PgS'],'2 ±1 mm',1,3,'mm','Legan & Burstone 1980')
add('Legan–Burstone','Surco mentolabial Si a Li-Pg\'','signed_line',['Si','Li','PgS'],'4 ±2 mm',2,6,'mm','Legan & Burstone 1980')
add('Legan–Burstone','Sn-Stms / Stmi-Me\'','ratio_decimal',['Sn','Stms','Stmi','MeS'],'0.5 descriptivo',unit='ratio',source='Legan & Burstone 1980')
add('Legan–Burstone','Exposición incisivo superior Stms-U1','distance',['Stms','U1i'],'2 ±2 mm',0,4,'mm','Legan & Burstone 1980')
add('Legan–Burstone','Brecha interlabial Stms-Stmi','distance',['Stms','Stmi'],'2 ±2 mm',0,4,'mm','Legan & Burstone 1980')

# Airway / cranio-cervical
add('Vía aérea','Faringe superior','distance',['AirSupA','AirSupP'],'2D descriptiva',unit='mm',source='McNamara')
add('Vía aérea','Faringe inferior','distance',['AirInfA','AirInfP'],'2D descriptiva',unit='mm',source='McNamara')
add('Cráneo-cervical','SN–OPT','obtuse',['S','N','CV2ip','CV2tg'],'≈92.2° ±6.0° en muestra histórica; dependiente de postura/población',86.2,98.2,source='Solow & Tallgren 1976')
add('Cráneo-cervical','SN–CVT','obtuse',['S','N','CV4ip','CV2tg'],'≈97.7° ±5.7° en muestra histórica; dependiente de postura/población',92.0,103.4,source='Solow & Tallgren 1976')
add('Cráneo-cervical','OPT–CVT','acute',['CV2ip','CV2tg','CV4ip','CV2tg'],'descriptivo',source='Solow/Tallgren')
add('Cráneo-cervical','McGregor/odontoides','obtuse',['Occ','PNS','C2ai','Od'],'96°–106° protocolo',96,106,source='Rocabado protocol')
add('Cráneo-cervical','C0–C1','point_to_line',['C1sup','Occ','PNS'],'4–9 mm',4,9,unit='mm',source='Rocabado protocol')
add('Cráneo-cervical','C1–C2','distance',['C1pi','C2pspin'],'4–9 mm',4,9,unit='mm',source='Rocabado protocol')
add('Cráneo-cervical','C3–RGn','distance',['C3','RGn'],'geometría auxiliar del triángulo hioideo',unit='mm',source='Rocabado protocol')
add('Cráneo-cervical','Altura triángulo hioideo H⊥C3–RGn','signed_toward',['H','C3','RGn','Me'],'4 ±0.6 mm (positivo hacia inferior)',3.4,4.6,unit='mm',source='Rocabado protocol')
add('Cráneo-cervical','H–RGn','distance',['H','RGn'],'geometría auxiliar del triángulo hioideo',unit='mm',source='Rocabado protocol')

ANALYSES=['Steiner','Downs','Tweed','Ricketts','Björk–Jarabak','McNamara','Wits','Holdaway','Powell','Burstone COGS','Legan–Burstone','Sassouni','Vía aérea','Cráneo-cervical','CVM C2–C4']

SASSOUNI_POINTS=('Sella inf.','ACB post.','ACB ant.','PNS','ANS','Sass Oc post.','Sass Oc ant.','Mand base post.','Mand base ant.')

POINT_HELP={
'S':'Sella: centro geométrico de la silla turca.','N':'Nasion: punto más anterior de la sutura frontonasal en la línea media.','A':'Subespinal (A): punto más profundo de la concavidad anterior del maxilar entre ANS y el proceso alveolar.','B':'Supramental (B): punto más profundo de la concavidad anterior mandibular entre el proceso alveolar y Pogonion.','Pg':'Pogonion óseo: punto más anterior del contorno de la sínfisis.','Gn':'Gnathion: punto anteroinferior del mentón óseo; si se construye, ubicarlo entre Pogonion y Menton según el protocolo adoptado.','Go':'Gonion: punto posteroinferior del ángulo mandibular; para Gonion construido, usar la bisectriz entre las tangentes al borde posterior de la rama y al borde inferior mandibular.','Me':'Menton: punto más inferior de la sínfisis mandibular.','Ar':'Articulare: intersección radiográfica del borde posterior de la rama/condilo con la base craneal.','Co':'Condylion: punto más posterosuperior de la cabeza condilar.','Po':'Porion: punto más superior del meato auditivo externo óseo.','Or':'Orbitale: punto más inferior del reborde orbitario.','Ba':'Basion: punto más inferior del margen anterior del foramen magno.','Pt':'PT de Ricketts: unión de la fisura pterigomaxilar con el foramen redondo.','Ptm':'Ptm: referencia de la fisura pterigomaxilar usada en COGS.','ANS':'Espina nasal anterior: extremo anterior de la espina nasal ósea.','PNS':'Espina nasal posterior: extremo posterior del paladar duro óseo.','U1i':'Borde incisal del incisivo central superior más prominente.','U1a':'Ápice radicular del mismo incisivo central superior.','L1i':'Borde incisal del incisivo central inferior más prominente.','L1a':'Ápice radicular del mismo incisivo central inferior.','OcP':'Plano oclusal funcional: punto posterior en la zona de contacto oclusal posterior/molares según el protocolo.','OcA':'Plano oclusal funcional: punto anterior, habitualmente el punto medio del overbite/incisivos según el protocolo.','SLineN':'Punto M de Steiner: punto medio de la curva en S del tejido blando entre Pronasale y Subnasale; NO usar Subnasale como sustituto.','GS':"Glabella blanda G': punto más anterior del contorno frontal blando.",'NS':"Nasion blando N': punto de tejido blando sobre Nasion.",'PgS':"Pogonion blando Pg': punto más anterior del mentón blando.",'MeS':"Menton blando Me': punto más inferior del mentón blando.",'Pr':'Pronasale: punto más anterior de la punta nasal.','Ls':'Labrale superius: punto más anterior del bermellón del labio superior.','Li':'Labrale inferius: punto más anterior del bermellón del labio inferior.','Sn':'Subnasale: unión de la base de la columela con el labio superior en la línea media.','Cm':'Columella: punto de referencia sobre el contorno de la columela.','GnS':"Gnathion blando Gn': punto anteroinferior del mentón blando.",'C':'Punto cervical: punto más profundo de la concavidad del cuello bajo el mentón para el ángulo mentocervical.','Si':'Surco mentolabial: punto de máxima concavidad entre labio inferior y mentón.','Stms':'Stomion superior: punto más inferior del labio superior en la hendidura labial.','Stmi':'Stomion inferior: punto más superior del labio inferior en la hendidura labial.','AirSupA':'Vía aérea superior de McNamara: punto en el contorno posterior del paladar blando desde el cual se mide la mínima distancia a la pared faríngea posterior.','AirSupP':'Vía aérea superior: punto más cercano de la pared faríngea posterior al punto del paladar blando seleccionado.','AirInfA':'Vía aérea inferior de McNamara: intersección del borde posterior de la lengua con el borde inferior mandibular.','AirInfP':'Vía aérea inferior: punto más cercano de la pared faríngea posterior al punto inferior anterior.','CV2tg':'cv2tg: punto tangente posterosuperior de la odontoides/C2 usado como punto superior común de OPT y CVT.','CV2ip':'cv2ip: punto posteroinferior de C2; con cv2tg forma OPT.','CV4ip':'cv4ip: punto posteroinferior de C4; con cv2tg forma CVT.','Occ':'Occ: punto occipital posterior que, junto con PNS, define el plano de McGregor.','Od':'Od: vértice superior del proceso odontoides.','C2ai':'Punto anteroinferior en la base del proceso odontoides para definir el plano odontoideo con Od.','C1sup':'Punto más superior del arco posterior del atlas; la distancia perpendicular al plano de McGregor representa C0–C1.','C1pi':'Punto más posterior e inferior del arco posterior del atlas para C1–C2.','C2pspin':'Punto más superior y posterior de la apófisis espinosa de C2 para C1–C2.','C3':'Punto anteroinferior del cuerpo de C3 usado con RGn para la base del triángulo hioideo.','H':'H: punto más superoanterior del cuerpo del hueso hioides usado en el triángulo hioideo.','RGn':'Retrognathion (RGn): punto más posterior de la sínfisis mandibular usado con C3 en el triángulo hioideo.','Sella inf.':'Punto inferior de Sella que ancla el plano basal de Sassouni, trazado paralelo al eje ACB post.–ACB ant.','ACB post.':'Punto posterior del eje de base craneal de Sassouni.','ACB ant.':'Punto anterior del eje de base craneal de Sassouni.','Sass Oc post.':'Punto posterior del plano oclusal empleado en la arquitectura de Sassouni.','Sass Oc ant.':'Punto anterior del plano oclusal empleado en la arquitectura de Sassouni.','Mand base post.':'Punto posterior del plano de base mandibular de Sassouni.','Mand base ant.':'Punto anterior del plano de base mandibular de Sassouni.'}


REFERENCES={
'Steiner':'Steiner CC. Cephalometrics for you and me. Am J Orthod. 1953;39(10):729–755. DOI 10.1016/0002-9416(53)90082-7.',
'Downs':'Downs WB. Variations in facial relationships: their significance in treatment and prognosis. Am J Orthod. 1948.',
'Tweed':'Tweed CH. The diagnostic facial triangle in the control of treatment objectives. Am J Orthod. 1969;55(6):651–667. DOI 10.1016/0002-9416(69)90041-4.',
'Ricketts':'Ricketts RM. A foundation for cephalometric communication. Am J Orthod. 1960;46(5):330–357. DOI 10.1016/0002-9416(60)90047-6.',
'Björk–Jarabak':'Björk A. Prediction of mandibular growth rotation. Am J Orthod. 1969;55(6):585–599; Jarabak & Fizzell, 1972.',
'McNamara':'McNamara JA Jr. A method of cephalometric evaluation. Am J Orthod. 1984;86(6):449–469. DOI 10.1016/S0002-9416(84)90352-X.',
'Wits':'Jacobson A. The Wits appraisal of jaw disharmony. Am J Orthod. 1975;67(2):125–138. DOI 10.1016/0002-9416(75)90065-2.',
'Holdaway':'Holdaway RA. A soft-tissue cephalometric analysis and its use in orthodontic treatment planning. Am J Orthod. 1983/1984.',
'Powell':'Powell N, Humphreys B. Proportions of the Aesthetic Face. Thieme-Stratton, 1984.',
'Burstone COGS':'Burstone CJ et al. Cephalometrics for orthognathic surgery. J Oral Surg. 1978;36(4):269–277. PMID 273073.',
'Legan–Burstone':'Legan HL, Burstone CJ. Soft tissue cephalometric analysis for orthognathic surgery. J Oral Surg. 1980;38(10):744–751. PMID 6932485.',
'Sassouni':'Sassouni V. A roentgenographic cephalometric analysis of cephalo-facio-dental relationships. Am J Orthod. 1955;41(10):735–764. DOI 10.1016/0002-9416(55)90171-8.',
'Vía aérea':'McNamara 1984. Medidas faríngeas laterales 2D: uso morfométrico/descriptivo, no diagnóstico de obstrucción o apnea.',
'Cráneo-cervical':'Solow & Tallgren: SN/OPT y SN/CVT como ángulos cráneo-cervicales. Protocolo de Rocabado: ángulo McGregor/odontoides, espacios C0-C1 y C1-C2 y triángulo hioideo. Los valores dependen de postura, técnica y población.',
'CVM C2–C4':'Baccetti/Franchi/McNamara CVM: estadios CS1–CS6 basados en morfología C2–C4; requiere juicio visual del observador.'}

COGS={
'Ar-Ptm // HP':((37.1,2.8),(32.8,1.9)),'Ptm-N // HP':((52.8,4.1),(50.9,3.0)),'Convexidad N-A-Pg':((3.9,6.4),(2.6,5.1)),'N-A // HP':((0.0,3.7),(-2.0,3.7)),'N-B // HP':((-5.3,6.7),(-6.9,4.3)),'N-Pg // HP':((-4.3,8.5),(-6.5,5.1)),'N-ANS ⟂ HP':((54.7,3.2),(50.0,2.4)),'ANS-Gn ⟂ HP':((68.6,3.8),(61.3,3.3)),'PNS-N ⟂ HP':((53.9,1.7),(50.6,2.2)),'MP-HP':((23.0,5.9),(24.2,5.0)),'U1-NF altura':((30.5,2.1),(27.5,1.7)),'L1-MP altura':((45.0,2.1),(40.8,1.8)),'Ar-Go':((52.0,4.2),(46.8,2.5)),'Go-Pg':((83.7,4.6),(74.3,5.8)),'Ar-Go-Gn':((119.1,6.5),(122.0,6.9)),'OP-HP':((6.2,5.1),(7.1,2.5)),'A-B / OP':((-1.1,2.0),(-0.4,2.5)),'U1-NF ángulo':((111.0,4.7),(112.5,5.3)),'L1-MP ángulo':((95.9,5.2),(95.9,5.7))}

def required_points(selected):
    out=[]
    for m in MEASUREMENTS:
        if m.analysis in selected:
            for p in m.pts:
                if p not in out: out.append(p)
            if m.kind.startswith('hp_'):
                for p in ('S','N','Po','Or','Me'):
                    if p not in out: out.append(p)
    if 'Sassouni' in selected:
        for p in SASSOUNI_POINTS:
            if p not in out: out.append(p)
    return out

def compute(m:Measurement, points, mm_per_px:float|None, face_direction='right'):
    p=lambda k: points[k]
    scale=mm_per_px or 1.0
    anterior=(1.0,0.0) if face_direction=='right' else (-1.0,0.0)
    k=m.kind; ps=m.pts
    if k=='angle3': return angle3(p(ps[0]),p(ps[1]),p(ps[2]))
    if k=='acute': return acute_lines(p(ps[0]),p(ps[1]),p(ps[2]),p(ps[3]))
    if k=='directed': return directed_lines(p(ps[0]),p(ps[1]),p(ps[2]),p(ps[3]))
    if k=='straight_dev': return signed_straight_deviation(p(ps[0]),p(ps[1]),p(ps[2]),anterior)
    if k=='obtuse': return obtuse_lines(p(ps[0]),p(ps[1]),p(ps[2]),p(ps[3]))
    if k=='anb': return angle3(p('S'),p('N'),p('A'))-angle3(p('S'),p('N'),p('B'))
    if k=='distance': return dist(p(ps[0]),p(ps[1]))*scale
    if k=='ratio': return 100.0*dist(p(ps[0]),p(ps[1]))/dist(p(ps[2]),p(ps[3]))
    if k=='ratio_decimal': return dist(p(ps[0]),p(ps[1]))/dist(p(ps[2]),p(ps[3]))
    if k=='diffdist': return (dist(p(ps[0]),p(ps[1]))-dist(p(ps[0]),p(ps[2])))*scale
    if k=='signed_line': return signed_point_line(p(ps[0]),p(ps[1]),p(ps[2]),anterior)*scale
    if k=='sline': return signed_point_line(p(ps[0]),p(ps[1]),p(ps[2]),anterior)*scale
    if k=='nperp':
        fh=oriented_axis(vec(p('Po'),p('Or')),anterior)
        return dot(vec(p(ps[1]),p(ps[0])),fh)*scale
    if k=='wits':
        o1,o2=p(ps[2]),p(ps[3]); axis=oriented_axis(vec(o1,o2),anterior)
        ao,bo=project(p(ps[0]),o1,o2),project(p(ps[1]),o1,o2)
        return dot(vec(bo,ao),axis)*scale
    if k=='hp_along_pair':
        h,_=hp_axes(points,anterior); return dot(vec(p(ps[0]),p(ps[1])),h)*scale
    if k=='hp_perp_pair':
        _,v=hp_axes(points,anterior); return abs(dot(vec(p(ps[0]),p(ps[1])),v))*scale
    if k=='hp_line_angle':
        h,_=hp_axes(points,anterior); return acute_lines(p(ps[0]),p(ps[1]),(0,0),h)
    if k=='point_to_line': return line_distance(p(ps[0]),p(ps[1]),p(ps[2]))*scale
    if k=='signed_toward':
        q,a,b,refp=p(ps[0]),p(ps[1]),p(ps[2]),p(ps[3])
        pr=project(q,a,b); t=unit(vec(a,b)); n=(-t[1],t[0])
        if dot(n,vec(project(refp,a,b),refp))<0: n=(-n[0],-n[1])
        return dot(vec(pr,q),n)*scale
    if k=='signed_chain':
        axis=oriented_axis(vec(p(ps[2]),p(ps[3])),anterior)
        return dot(vec(p(ps[0]),p(ps[1])),axis)*scale
    raise ValueError(k)

def reference_for(m:Measurement, sex=''):
    if m.analysis=='Burstone COGS' and m.name in COGS:
        male,female=COGS[m.name]
        if sex=='male': return f"♂ {male[0]:g} ±{male[1]:g} {m.unit} · muestra histórica"
        if sex=='female': return f"♀ {female[0]:g} ±{female[1]:g} {m.unit} · muestra histórica"
        return f"♂ {male[0]:g}±{male[1]:g}; ♀ {female[0]:g}±{female[1]:g} {m.unit} · muestra histórica"
    return m.ref

def classify(m,value,sex=''):
    if m.analysis=='Burstone COGS' and m.name in COGS and sex in ('male','female'):
        pair=COGS[m.name][0 if sex=='male' else 1]; lo,hi=pair[0]-pair[1],pair[0]+pair[1]
        if value<lo: return 'Por debajo de ±1 DE de la muestra histórica; no equivale a diagnóstico.'
        if value>hi: return 'Por encima de ±1 DE de la muestra histórica; no equivale a diagnóstico.'
        return 'Dentro de ±1 DE de la muestra histórica; no equivale a normalidad universal.'
    if m.lo is None or m.hi is None: return 'Descriptivo / interpretar con referencia, edad, sexo y población cuando corresponda.'
    if value<m.lo: return 'Por debajo de la referencia adoptada.'
    if value>m.hi: return 'Por encima de la referencia adoptada.'
    return 'Dentro de la referencia adoptada.'

def sassouni(points,mm_per_px=None):
    need=SASSOUNI_POINTS
    if not all(k in points for k in need): return None
    d=vec(points['ACB post.'],points['ACB ant.']); basal=(points['Sella inf.'],(points['Sella inf.'][0]+d[0],points['Sella inf.'][1]+d[1])); pal=(points['PNS'],points['ANS']); oc=(points['Sass Oc post.'],points['Sass Oc ant.']); mand=(points['Mand base post.'],points['Mand base ant.'])
    o,rms=least_squares_line_center([basal,pal,oc,mand]); scale=mm_per_px or 1.0
    bp=acute_lines(*basal,*pal); pm=acute_lines(*pal,*mand)
    residuals=[]
    planes=[('basal',basal),('palatal',pal),('oclusal',oc),('mandibular',mand)]
    for name,plane in planes:
        others=[p for n,p in planes if n!=name]
        oo,_=least_squares_line_center(others)
        residuals.append((line_distance(oo,*plane),name))
    residuals.sort(reverse=True)
    candidate=residuals[0][1] if len(residuals)>1 and residuals[0][0]>=2*max(residuals[1][0],1e-9) else 'sin plano dominante claro'
    return {'O':o,'rms':rms*scale,'unit':'mm' if mm_per_px else 'px','basal_palatal':bp,'palatal_mandibular':pm,'dominant_candidate':candidate}
