
import streamlit as st
import sqlite3, hashlib, secrets, hmac, os, json, csv, io, random
from datetime import datetime, date, timedelta
from pathlib import Path
import pandas as pd
import plotly.express as px
import urllib.request

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "becas_ia.db"
st.set_page_config(page_title="ABOGADOS DEL DIABLO | BECAS IA", page_icon="🔥", layout="wide", initial_sidebar_state="expanded")

RED="#D71920"; DARK="#111111"; FIRE="#FF5A1F"; GOLD="#FFB000"
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800;900&display=swap');
html, body, [class*="css"] {{font-family:Montserrat,sans-serif;}}
.stApp {{background:linear-gradient(145deg,#090909 0%,#171113 52%,#240d0d 100%); color:#f5f5f5;}}
[data-testid="stSidebar"] {{background:linear-gradient(180deg,#080808,#260b0b); border-right:1px solid #7e1b1b;}}
.hero {{padding:25px 28px;border:1px solid #8f2020;border-radius:18px;background:radial-gradient(circle at 90% 10%,#762018 0%,#251010 38%,#101010 78%);margin-bottom:18px;box-shadow:0 12px 40px #0008;}}
.hero h1 {{font-size:34px;line-height:1.08;font-weight:900;letter-spacing:1px;margin:0;color:white;}}
.hero p {{color:#ffc5b4;margin:8px 0 0 0;}}
.kpi {{background:linear-gradient(135deg,#211313,#101010);border:1px solid #692020;padding:16px;border-radius:14px;}}
.kpi small {{color:#e9a69b;font-weight:700;letter-spacing:1px;}}
.kpi h2 {{margin:5px 0 0;color:white;font-size:30px;}}
.section {{border-left:4px solid #e12626;padding:4px 0 4px 12px;margin:18px 0 12px;font-weight:800;font-size:19px;}}
div.stButton>button {{background:linear-gradient(90deg,#a90f18,#f04a1d);color:white;border:0;border-radius:9px;font-weight:800;}}
div.stButton>button:hover {{background:linear-gradient(90deg,#d71920,#ff7a1f);color:white;}}
div[data-testid="stMetric"] {{background:#1b1111;padding:12px;border:1px solid #642020;border-radius:12px;}}
.stAlert {{border-radius:12px;}}
footer {{visibility:hidden;}}
</style>
""", unsafe_allow_html=True)

def conn():
    c=sqlite3.connect(DB_PATH, check_same_thread=False)
    c.row_factory=sqlite3.Row
    return c

def hash_pw(pw, salt=None):
    salt=salt or secrets.token_bytes(16)
    dk=hashlib.pbkdf2_hmac("sha256",pw.encode(),salt,310000)
    return salt.hex()+":"+dk.hex()

def verify_pw(pw, stored):
    try:
        s,h=stored.split(":")
        return hmac.compare_digest(hashlib.pbkdf2_hmac("sha256",pw.encode(),bytes.fromhex(s),310000).hex(),h)
    except Exception: return False

def sheets_api(action, **payload):
    url = st.secrets.get("GOOGLE_SHEETS_API_URL", "")
    key = st.secrets.get("GOOGLE_SHEETS_API_KEY", "")

    if not url or not key:
        raise RuntimeError("Falta configurar Google Sheets en Secrets.")

    body = json.dumps({
        "action": action,
        "api_key": key,
        **payload
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(req, timeout=25) as response:
        result = json.loads(response.read().decode("utf-8"))

    if not result.get("ok"):
        raise RuntimeError(result.get("error", "Error en Google Sheets"))

    return result

def log_event(user, role, action, module, detail="", severity="INFO"):
    c=conn()
    c.execute("INSERT INTO audit(ts,user,role,action,module,detail,severity) VALUES(?,?,?,?,?,?,?)",
      (datetime.now().isoformat(timespec="seconds"),user,role,action,module,detail,severity))
    c.commit(); c.close()

def init_db():
    c=conn()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, full_name TEXT, role TEXT, pw TEXT, active INTEGER DEFAULT 1, created TEXT);
    CREATE TABLE IF NOT EXISTS applicants(id INTEGER PRIMARY KEY, code TEXT UNIQUE, name TEXT, age INTEGER, career TEXT, semester INTEGER, zone TEXT, family_size INTEGER, income REAL, average REAL, address_group TEXT, identity_flag TEXT, risk_flag TEXT, original_score REAL, corrected_score REAL, status TEXT, history TEXT, docs TEXT, created TEXT);
    CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY, applicant_code TEXT, reviewer TEXT, decision TEXT, reason TEXT, ts TEXT);
    CREATE TABLE IF NOT EXISTS appeals(id INTEGER PRIMARY KEY, applicant_code TEXT, subject TEXT, grounds TEXT, status TEXT, resolution TEXT, created TEXT, updated TEXT);
    CREATE TABLE IF NOT EXISTS incidents(id INTEGER PRIMARY KEY, title TEXT, type TEXT, severity TEXT, description TEXT, status TEXT, owner TEXT, created TEXT);
    CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, ts TEXT, user TEXT, role TEXT, action TEXT, module TEXT, detail TEXT, severity TEXT);
    """)
    if c.execute("SELECT COUNT(*) FROM applicants").fetchone()[0]==0: seed_applicants(c)
    c.commit(); c.close()

def seed_applicants(c):
    random.seed(1433)
    zones=["Centro","Norte","Sur","Periférica A","Periférica B","Periférica C","Valle Alto","Valle Bajo"]
    careers=["Derecho","Medicina","Ingeniería de Sistemas","Administración","Psicología","Arquitectura","Bioquímica","Comunicación"]
    first=["Natalia","Valeria","Camila","Daniela","María","Lucía","Andrea","Gabriela","Sofía","Paola","Diego","Mateo","Joaquín","Sebastián","Adrián","Carlos","Luis","Marco","José","Fernando"]
    last=["Rojas","Vargas","Mendoza","Quispe","Flores","Gutiérrez","Rivera","Cárdenas","Paredes","Salazar","Torrez","Mamani","Aguilar","Calle","Soria","Choque","Arias","Medina","Cruz","López"]
    for i in range(1,121):
        name=f"{first[(i*7)%len(first)]} {last[(i*3)%len(last)]} {last[(i*11+4)%len(last)]}"
        zone=zones[(i*5)%len(zones)]
        income=random.randint(900,7800)
        avg=round(random.uniform(55,99),2)
        family=random.randint(2,8)
        identity="SIN ALERTA"; risk="SIN ALERTA"
        if i==17:
            name="Natalia Rojas Mendoza"; identity="COINCIDENCIA ERRÓNEA"; risk="DEUDA DE TERCERO"; income=1850; avg=94.5; zone="Sur"
        if i in [22,39,51,68,74,89,103,117]:
            identity="REVISIÓN PENDIENTE"
        # Three peripheral zones receive an artificial penalty, flagged as an unvalidated proxy.
        penalty=8 if zone in ["Periférica A","Periférica B","Periférica C"] else 0
        base_score=avg*0.55 + max(0,100-(income/100))*0.30 + family*1.2
        original=round(max(0,min(100,base_score-penalty)),2)
        corrected=round(max(0,min(100,base_score)),2)
        status="PRESELECCIONADO" if original>=78 else "NO SELECCIONADO"
        if i==17: status="RECHAZADO POR ALERTA"
        if i in [9,31]: status="SELECCIONADO"
        hist=[
          f"{date(2026,11,3)+timedelta(days=i%5)} · Solicitud recibida y código asignado.",
          f"{date(2026,11,4)+timedelta(days=i%4)} · Validación documental automatizada.",
          f"{date(2026,11,6)+timedelta(days=i%3)} · Puntaje inicial {original}/100.",
          "Revisión humana: no realizada" if i%6 else "Revisión humana: expediente revisado parcialmente."
        ]
        docs=["Formulario de postulación","Certificado de notas","Declaración de ingresos","Composición familiar"]
        if i%4==0: docs.append("Respaldo domiciliario")
        c.execute("""INSERT INTO applicants(code,name,age,career,semester,zone,family_size,income,average,address_group,identity_flag,risk_flag,original_score,corrected_score,status,history,docs,created)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (f"CB-2026-{i:03d}",name,random.randint(18,27),careers[i%len(careers)],random.randint(1,8),zone,family,income,avg,zone,identity,risk,original,corrected,status,json.dumps(hist,ensure_ascii=False),json.dumps(docs,ensure_ascii=False),datetime.now().isoformat()))
    # Preload the case's known procedural and privacy incidents.
    incidents=[
    ("Coincidencia aproximada de identidad – expediente CB-2026-017","IDENTIDAD","ALTA","Se atribuyó una deuda a Natalia Rojas Mendoza por coincidencia de nombre con persona distinta. Requiere cotejo de identificadores y revisión humana.","ABIERTO","Comité de Becas"),
    ("Penalización territorial uniforme","SESGO / CRITERIO","ALTA","Tres zonas periféricas recibieron reducción uniforme de puntaje sin justificación individual documentada.","EN INVESTIGACIÓN","Unidad de Evaluación"),
    ("Revisión manual incompleta","DEBIDO PROCESO","ALTA","Solo 10 de 120 expedientes fueron revisados manualmente; los restantes se confirmaron por cierre de cronograma.","ABIERTO","Secretaría del Comité"),
    ("Exposición de datos personales de 18 postulantes","SEGURIDAD / PRIVACIDAD","CRÍTICA","Copia con direcciones, ingresos y referencias de salud fue difundida con nombres visibles. Activar contención, preservación de evidencia y notificación interna.","CONTENCIÓN PENDIENTE","Responsable de Seguridad"),
    ("Potencial conflicto de interés en dos expedientes","INTEGRIDAD","MEDIA","Dos expedientes revisados corresponden a familiares de personal. El vínculo no demuestra trato favorable; corresponde declarar y gestionar recusación.","PENDIENTE DE DECLARACIÓN","Comité de Ética")
    ]
    for x in incidents:
        c.execute("INSERT INTO incidents(title,type,severity,description,status,owner,created) VALUES(?,?,?,?,?,?,?)",(*x,datetime.now().isoformat(timespec="seconds")))

init_db()

def header():
    st.markdown("""<div class="hero"><h1>🔥 ABOGADOS DEL DIABLO</h1><p>OBSERVATORIO JURÍDICO · BECAS IA · CASO INTEGRADOR 2026</p><p style="font-size:12px;letter-spacing:2px;color:#ff8b6b">AUDITORÍA · DEBIDO PROCESO · GOBIERNO DE DATOS · RESPONSABILIDAD</p></div>""",unsafe_allow_html=True)

def kpi(label,val,sub=""):
    st.markdown(f'<div class="kpi"><small>{label}</small><h2>{val}</h2><span style="color:#bd9b96;font-size:12px">{sub}</span></div>',unsafe_allow_html=True)


def login_screen():
    header()
    st.markdown("<div class='section'>ACCESO CONTROLADO AL SISTEMA</div>", unsafe_allow_html=True)

    c = conn()
    count = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    c.close()

    if count == 0:
        st.warning("Primer acceso: registre la cuenta administradora.")
        with st.form("bootstrap"):
            u = st.text_input("Usuario", placeholder="admin_becas")
            n = st.text_input("Nombre completo")
            p = st.text_input("Contraseña (mínimo 12 caracteres)", type="password")
            p2 = st.text_input("Repita la contraseña", type="password")
            ok = st.form_submit_button("CREAR ADMINISTRADOR")

        if ok:
            if not u.strip() or not n.strip() or len(p) < 12 or p != p2:
                st.error("Revise los datos y la contraseña.")
            else:
                c = conn()
                c.execute(
                    "INSERT INTO users(username,full_name,role,pw,created) VALUES(?,?,?,?,?)",
                    (u.strip(), n.strip(), "Administrador", hash_pw(p),
                     datetime.now().isoformat())
                )
                c.commit()
                c.close()
                st.success("Administrador creado.")
                st.rerun()

    else:
        with st.form("login"):
            u = st.text_input("Usuario")
            p = st.text_input("Contraseña", type="password")
            ok = st.form_submit_button("INGRESAR")

        if ok:
            try:
                account = None

                c = conn()
                row = c.execute(
                    "SELECT * FROM users WHERE username=? AND active=1",
                    (u.strip(),)
                ).fetchone()
                c.close()

                if row and verify_pw(p, row["pw"]):
                    account = {
                        "username": row["username"],
                        "name": row["full_name"],
                        "role": row["role"]
                    }
                else:
                    result = sheets_api(
                        "get_login_record",
                        username=u.strip()
                    )
                    record = result.get("user")

                    if record and record.get("active") and verify_pw(
                        p, record.get("pw_hash", "")
                    ):
                        account = {
                            "username": record["username"],
                            "name": record["full_name"],
                            "role": record["role"]
                        }

                if account:
                    st.session_state.auth = account
                    log_event(
                        account["username"],
                        account["role"],
                        "INICIO DE SESIÓN",
                        "AUTENTICACIÓN",
                        "Acceso exitoso"
                    )
                    st.rerun()
                else:
                    st.error("Credenciales incorrectas o cuenta pendiente de aprobación.")

            except Exception as e:
                st.error(f"Error de conexión: {e}")

    st.caption("Entorno académico demostrativo. Utilice datos ficticios; no cargue documentos personales reales.")

if "auth" not in st.session_state:
    login_screen(); st.stop()

user=st.session_state.auth
header()
with st.sidebar:
    st.markdown("## 🔥 PANEL DE CONTROL")
    st.write(f"**{user['name']}**")
    st.caption(f"{user['role']} · @{user['username']}")
    if st.button("Cerrar sesión",use_container_width=True):
        log_event(user["username"],user["role"],"CIERRE DE SESIÓN","AUTENTICACIÓN")
        st.session_state.pop("auth",None); st.rerun()
    st.divider()
    pages=["Panel ejecutivo","Postulantes (120)","Expediente individual","Matriz de puntuación","Auditoría de equidad","Reclamos y recursos","Incidentes y privacidad","Comité y conflictos","Marco normativo","Auditoría del sistema","Administración de usuarios","Dictamen del caso"]
    allowed={
      "Administrador":pages,
      "Responsable de becas":pages[:9]+["Dictamen del caso"],
      "Evaluador":pages[:6]+["Comité y conflictos","Marco normativo","Dictamen del caso"],
      "Revisor":pages[:6]+["Marco normativo","Dictamen del caso"],
      "Auditor":pages[:1]+pages[6:10]+["Dictamen del caso"],
      "Postulante":["Expediente individual","Reclamos y recursos","Marco normativo"]
    }
    menu=st.radio("MÓDULOS",allowed.get(user["role"],pages))
    st.caption("CASO: 120 postulantes · 25 becas")
    st.caption("Versión académica 2.0 · 30/11/2026")

c=conn()
df=pd.read_sql_query("SELECT * FROM applicants ORDER BY code",c)
total=len(df)
selected=int((df.status=="SELECCIONADO").sum())
alerts=int((df.identity_flag!="SIN ALERTA").sum())
c.close()

if menu=="Panel ejecutivo":
    st.markdown("<div class='section'>CENTRO DE INTELIGENCIA Y CONTROL</div>",unsafe_allow_html=True)
    cols=st.columns(4)
    with cols[0]: kpi("POSTULANTES",total,"Expedientes simulados")
    with cols[1]: kpi("BECAS DISPONIBLES","25","Cupo fijado en el caso")
    with cols[2]: kpi("ALERTAS DE IDENTIDAD",alerts,"Coincidencias y revisiones")
    with cols[3]: kpi("REVISIÓN HUMANA","10 / 120","Dato del supuesto fáctico")
    left,right=st.columns([1.3,1])
    with left:
        st.markdown("<div class='section'>DISTRIBUCIÓN DE ESTADOS</div>",unsafe_allow_html=True)
        chart=df.status.value_counts().rename_axis("Estado").reset_index(name="Expedientes")
        st.plotly_chart(px.bar(chart,x="Estado",y="Expedientes",color="Estado",template="plotly_dark"),use_container_width=True)
    with right:
        st.markdown("<div class='section'>RIESGOS PRIORITARIOS</div>",unsafe_allow_html=True)
        st.error("CRÍTICO · Exposición pública de 18 filas con datos personales.")
        st.warning("ALTO · Falso positivo de identidad y atribución de deuda ajena.")
        st.warning("ALTO · Penalización territorial sin motivación acreditada.")
        st.info("PENDIENTE · Determinar impacto real de cada variable y reordenar el ranking.")
    st.markdown("<div class='section'>ALCANCE DE LA SIMULACIÓN</div>",unsafe_allow_html=True)
    st.write("El sistema contiene 120 perfiles enteramente ficticios. Se han sembrado deliberadamente eventos que reflejan los cinco bloques del caso: decisión automatizada, error de identidad, posible sesgo territorial, revisión insuficiente y divulgación de datos.")
    st.caption("Los puntajes son datos didácticos generados para explorar escenarios; no representan una decisión válida de adjudicación.")

elif menu=="Postulantes (120)":
    st.markdown("<div class='section'>REGISTRO CENTRAL DE POSTULACIONES</div>",unsafe_allow_html=True)
    f1,f2,f3=st.columns(3)
    q=f1.text_input("Buscar código o nombre")
    z=f2.selectbox("Zona",["Todas"]+sorted(df.zone.unique().tolist()))
    s=f3.selectbox("Estado",["Todos"]+sorted(df.status.unique().tolist()))
    view=df.copy()
    if q: view=view[view.apply(lambda r:q.lower() in str(r.code).lower() or q.lower() in str(r.name).lower(),axis=1)]
    if z!="Todas": view=view[view.zone==z]
    if s!="Todos": view=view[view.status==s]
    st.dataframe(view[["code","name","age","career","zone","income","average","original_score","corrected_score","identity_flag","status"]],use_container_width=True,hide_index=True)
    st.download_button("Exportar listado CSV",view.to_csv(index=False).encode("utf-8-sig"),"postulantes_becas_120.csv","text/csv")
    st.caption("Los datos son ficticios. Los datos de ingresos se expresan en Bs y se han generado aleatoriamente.")

elif menu=="Expediente individual":
    st.markdown("<div class='section'>EXPEDIENTE, TRAZABILIDAD E HISTORIAL</div>",unsafe_allow_html=True)
    code=st.selectbox("Seleccione expediente",df.code.tolist(),index=16)
    row=df[df.code==code].iloc[0]
    a,b,d=st.columns(3)
    a.metric("Puntaje original",f"{row.original_score:.2f}/100")
    b.metric("Puntaje sin penalización territorial",f"{row.corrected_score:.2f}/100")
    d.metric("Estado",row.status)
    st.subheader(f"{row['name']} · {row.code}")
    st.write(f"**Carrera:** {row.career} · **Semestre:** {row.semester} · **Edad:** {row.age}")
    st.write(f"**Zona declarada:** {row.zone} · **Composición familiar:** {row.family_size} integrantes · **Ingreso mensual:** Bs {row.income:,.0f}")
    st.write(f"**Promedio académico:** {row.average:.2f}")
    if row.identity_flag!="SIN ALERTA": st.error(f"Alerta de identidad: {row.identity_flag} · {row.risk_flag}")
    st.markdown("**Documentación declarada**")
    for x in json.loads(row.docs): st.write("• "+x)
    st.markdown("**Historial cronológico**")
    for item in json.loads(row.history): st.write("▸ "+item)
    with st.expander("Registrar revisión humana"):
        with st.form("review"):
            decision=st.selectbox("Resultado",["Confirmar sin observaciones","Solicitar subsanación","Rectificar registro","Suspender decisión para verificación"])
            reason=st.text_area("Fundamentación y evidencia revisada")
            submitted=st.form_submit_button("Guardar revisión")
        if submitted:
            if not reason.strip(): st.error("La motivación es obligatoria.")
            else:
                c=conn(); c.execute("INSERT INTO reviews(applicant_code,reviewer,decision,reason,ts) VALUES(?,?,?,?,?)",(code,user["username"],decision,reason,datetime.now().isoformat())); c.commit(); c.close()
                log_event(user["username"],user["role"],"REVISIÓN DE EXPEDIENTE","POSTULANTES",f"{code}: {decision}")
                st.success("Revisión registrada."); st.rerun()
    c=conn(); rev=pd.read_sql_query("SELECT reviewer,decision,reason,ts FROM reviews WHERE applicant_code=? ORDER BY id DESC",(code,),c); c.close()
    if len(rev): st.dataframe(rev,use_container_width=True,hide_index=True)

elif menu=="Matriz de puntuación":
    st.markdown("<div class='section'>RECONSTRUCCIÓN DEL MODELO DE CALIFICACIÓN</div>",unsafe_allow_html=True)
    st.warning("La fórmula de esta demostración es sintética. El supuesto no proporciona pesos ni reglas exactas del proveedor; por tanto, no se atribuye esta fórmula al sistema real.")
    st.latex(r"S=0.55A+0.30E+1.2F-P_z")
    st.write("A = promedio académico normalizado; E = componente económico simulado; F = tamaño familiar; Pz = penalización territorial simulada de 8 puntos en tres zonas periféricas.")
    st.dataframe(df[["code","name","average","income","family_size","zone","original_score","corrected_score","status"]].sort_values("original_score",ascending=False),use_container_width=True,hide_index=True)
    st.markdown("**Análisis de sensibilidad**")
    p=st.slider("Penalización territorial hipotética",0,15,8)
    tmp=df.copy(); tmp["score_sensitivity"]=(tmp.corrected_score-tmp.zone.isin(["Periférica A","Periférica B","Periférica C"])*p).clip(0,100)
    tmp=tmp.sort_values("score_sensitivity",ascending=False)
    st.write(f"Con penalización de {p} puntos, cambian de posición los siguientes expedientes:")
    st.dataframe(tmp[["code","name","zone","score_sensitivity"]].head(30),use_container_width=True,hide_index=True)
    st.caption("La simulación permite observar variaciones. No prueba por sí sola discriminación ni causalidad; la institución debe justificar pertinencia, necesidad, proporcionalidad y evidencia de cada variable.")

elif menu=="Auditoría de equidad":
    st.markdown("<div class='section'>EVALUACIÓN DE IMPACTO Y POSIBLES PROXIES</div>",unsafe_allow_html=True)
    tmp=df.copy(); tmp["periferica"]=tmp.zone.isin(["Periférica A","Periférica B","Periférica C"])
    summary=tmp.groupby("periferica").agg(postulantes=("code","count"),puntaje_original=("original_score","mean"),puntaje_corregido=("corrected_score","mean"),ingreso_promedio=("income","mean"),promedio_academico=("average","mean")).reset_index()
    summary["grupo"]=summary.periferica.map({True:"Tres zonas periféricas",False:"Otras zonas"})
    st.dataframe(summary[["grupo","postulantes","puntaje_original","puntaje_corregido","ingreso_promedio","promedio_academico"]].round(2),use_container_width=True,hide_index=True)
    st.plotly_chart(px.box(tmp,x="periferica",y="original_score",color="periferica",template="plotly_dark",labels={"periferica":"Zona periférica","original_score":"Puntaje"}),use_container_width=True)
    st.markdown("**Preguntas de auditoría**")
    for q in ["¿Qué evidencia empírica relaciona domicilio con riesgo de interrupción académica?","¿La variable mide una necesidad real o funciona como proxy socioeconómico?","¿Se evaluaron falsos positivos, falsos negativos y efectos diferenciados?","¿Se informó a los postulantes sobre fuentes, variables y revisión?","¿Existe una alternativa menos lesiva y verificable?"]:
        st.write("□ "+q)
    st.info("Conclusión provisional: la reducción uniforme exige justificación objetiva y documentada. La diferencia estadística simulada es una señal de auditoría, no una declaración automática de ilegalidad.")

elif menu=="Reclamos y recursos":
    st.markdown("<div class='section'>VENTANILLA DE RECLAMOS, RECTIFICACIÓN Y REVISIÓN</div>",unsafe_allow_html=True)
    with st.form("appeal"):
        code=st.selectbox("Expediente",df.code.tolist(),index=16)
        subject=st.selectbox("Tipo de solicitud",["Acceso y explicación de decisión","Rectificación de identidad/datos","Impugnación de puntaje","Revisión humana","Solicitud de preservación de evidencia","Reclamo por divulgación de datos"])
        grounds=st.text_area("Fundamentos, hechos y evidencia")
        ok=st.form_submit_button("Registrar reclamo")
    if ok:
        if not grounds.strip(): st.error("Debe describir los fundamentos.")
        else:
            c=conn(); c.execute("INSERT INTO appeals(applicant_code,subject,grounds,status,created,updated) VALUES(?,?,?,?,?,?)",(code,subject,grounds,"RECIBIDO",datetime.now().isoformat(),datetime.now().isoformat())); c.commit(); c.close()
            log_event(user["username"],user["role"],"REGISTRO DE RECLAMO","RECURSOS",f"{code}: {subject}")
            st.success("Solicitud registrada."); st.rerun()
    c=conn(); ap=pd.read_sql_query("SELECT * FROM appeals ORDER BY id DESC",c); c.close()
    if len(ap):
        st.dataframe(ap,use_container_width=True,hide_index=True)
        if user["role"] in ["Administrador","Responsable de becas"]:
            with st.form("resolve"):
                aid=st.selectbox("Solicitud a gestionar",ap.id.tolist())
                status=st.selectbox("Estado",["EN ANÁLISIS","SUBSANACIÓN REQUERIDA","RESUELTO","DERIVADO"])
                resolution=st.text_area("Respuesta motivada")
                done=st.form_submit_button("Actualizar solicitud")
            if done and resolution.strip():
                c=conn(); c.execute("UPDATE appeals SET status=?,resolution=?,updated=? WHERE id=?",(status,resolution,datetime.now().isoformat(),aid)); c.commit(); c.close()
                log_event(user["username"],user["role"],"ACTUALIZACIÓN DE RECLAMO","RECURSOS",f"ID {aid}: {status}"); st.rerun()
    else: st.info("Aún no existen reclamos registrados.")

elif menu=="Incidentes y privacidad":
    st.markdown("<div class='section'>GESTIÓN DE INCIDENTES Y BRECHA DE DATOS</div>",unsafe_allow_html=True)
    c=conn(); inc=pd.read_sql_query("SELECT * FROM incidents ORDER BY id",c); c.close()
    st.dataframe(inc,use_container_width=True,hide_index=True)
    st.subheader("Protocolo de respuesta para las 18 filas expuestas")
    steps=["Contener la difusión y restringir accesos/copias no autorizadas.","Preservar evidencia, logs, cronología y cadena de custodia.","Identificar categorías de datos, titulares, destinatarios y alcance.","Evaluar riesgos y daños previsibles para postulantes y familiares.","Activar responsable institucional y asesoría jurídica; documentar decisiones.","Determinar comunicaciones y medidas de reparación conforme al marco aplicable.","Revisar permisos, capacitación, controles de exportación y prevención de recurrencia."]
    for i,x in enumerate(steps,1): st.write(f"**{i}.** {x}")
    st.error("No se deben publicar datos personales para demostrar una irregularidad. La denuncia debe usar versiones anonimizadas, evidencia minimizada y canales competentes.")
    with st.expander("Registrar nuevo incidente"):
        with st.form("incident"):
            title=st.text_input("Título"); typ=st.selectbox("Categoría",["PRIVACIDAD","SEGURIDAD","INTEGRIDAD","DEBIDO PROCESO","OTRO"]); sev=st.selectbox("Severidad",["BAJA","MEDIA","ALTA","CRÍTICA"]); desc=st.text_area("Descripción"); owner=st.text_input("Responsable")
            ok=st.form_submit_button("Registrar incidente")
        if ok and title and desc:
            c=conn(); c.execute("INSERT INTO incidents(title,type,severity,description,status,owner,created) VALUES(?,?,?,?,?,?,?)",(title,typ,sev,desc,"ABIERTO",owner,datetime.now().isoformat())); c.commit(); c.close()
            log_event(user["username"],user["role"],"ALTA DE INCIDENTE","SEGURIDAD",title,sev); st.rerun()

elif menu=="Comité y conflictos":
    st.markdown("<div class='section'>GOBIERNO DEL PROCESO Y PREVENCIÓN DE CONFLICTOS</div>",unsafe_allow_html=True)
    st.write("El supuesto refiere dos expedientes de familiares de personal entre los diez revisados. Ese vínculo, por sí solo, no demuestra favoritismo ni irregularidad.")
    st.markdown("**Controles que deben documentarse**")
    controls=["Declaración de intereses de cada integrante del comité.","Identificación de parentesco, dependencia jerárquica o interés económico.","Abstención/recusación del evaluador cuando corresponda.","Asignación de revisor independiente y registro de sustitución.","Motivación individual de cada decisión y acceso restringido al expediente.","Acta de deliberación, quorum, votación y firma responsable."]
    for x in controls: st.write("☐ "+x)
    st.subheader("Registro de declaración / abstención")
    with st.form("conflict"):
        member=st.text_input("Integrante del comité")
        relation=st.text_input("Relación o interés declarado")
        action=st.selectbox("Medida",["Sin conflicto declarado","Abstención voluntaria","Recusación solicitada","Revisión independiente"])
        note=st.text_area("Observaciones")
        ok=st.form_submit_button("Registrar en auditoría")
    if ok:
        log_event(user["username"],user["role"],"DECLARACIÓN DE INTERESES","COMITÉ",f"{member} | {relation} | {action} | {note}"); st.success("Declaración registrada en bitácora.")

elif menu=="Marco normativo":
    st.markdown("<div class='section'>MATRIZ JURÍDICO-NORMATIVA Y DE CONTROL</div>",unsafe_allow_html=True)
    rows=[
    ("D.S. 1433 – Reglamento General de Universidades Privadas, art. 16","Cupos; requisitos; procedimiento de calificación; seguimiento, evaluación y apoyo al becario.","El procedimiento de selección debe estar regulado y ser verificable.","Marco universitario del caso."),
    ("Reglamento Estudiantil UNIFRANZ, art. 73 (versión pública consultada)","Remite tipos, requisitos, condiciones y procedimientos al Reglamento de Becas.","Debe revisarse la versión institucional vigente y el Reglamento específico aplicable.","Fuente institucional pública; verificar vigencia."),
    ("Reglamento de Becas UNIFRANZ (versión pública consultada)","Contiene reglas internas sobre tipos de beca, obligaciones y aspectos no previstos.","Aplicar el texto vigente, no asumir que una versión antigua sigue vigente.","Validar versión aprobada y resoluciones posteriores."),
    ("CPE arts. 14, 21, 115 y 117","Igualdad/no discriminación; privacidad e intimidad; debido proceso y tutela.","Decisiones motivadas, trato no arbitrario y protección de información.","Análisis constitucional general."),
    ("PISI AGETIC – control 3.2.1","Administración de accesos, cancelación y privilegios.","Roles, altas/bajas, privilegio mínimo y autorizaciones.","Referencia técnica; ámbito público."),
    ("PISI AGETIC – control 3.2.2","Responsabilidades de autenticación.","Credenciales individuales y deber de custodia.","Referencia técnica; ámbito público."),
    ("PISI AGETIC – control 3.2.3","Revisión, eliminación o ajuste de derechos de acceso.","Revisiones periódicas y revocación oportuna.","Referencia técnica; ámbito público."),
    ("Lineamientos CTIC-EPB – 5.1.5 y 5.1.6","Credenciales/secretos y creación de logs.","No exponer secretos; registrar cuándo, qué, dónde, quién y origen.","Referencia técnica de desarrollo."),
    ("PISI – clasificación, transferencia e incidentes","Custodia, manejo de medios, transferencia y gestión de incidentes.","Contener filtración, preservar evidencia y restringir divulgación.","Referencia técnica; ámbito público.")
    ]
    st.dataframe(pd.DataFrame(rows,columns=["Fuente","Contenido relevante","Aplicación al caso","Alcance/precaución"]),use_container_width=True,hide_index=True)
    st.warning("La plataforma no sustituye el análisis del Reglamento de Becas vigente ni una opinión jurídica institucional. Los documentos PISI/CTIC-EPB son lineamientos del sector público y aquí se emplean como marco técnico de referencia.")
    st.markdown("**Fuentes de consulta**")
    st.markdown("- [D.S. 1433 – Lexivox](https://www.lexivox.org/norms/BO-RE-DSN1433.xhtml)\n- [Reglamentos UNIFRANZ](https://unifranz.edu.bo/universidad/reglamentos-universidad/)\n- [Reglamento Estudiantil UNIFRANZ](https://unifranz.edu.bo/images/documentos-sgc/Reglamento-Estudiantil.pdf)\n- [Reglamento de Becas UNIFRANZ](https://unifranz.edu.bo/images/documentos-sgc/Reglamento-de-Becas.pdf)")

elif menu=="Auditoría del sistema":
    st.markdown("<div class='section'>BITÁCORA DE EVENTOS Y TRAZABILIDAD</div>",unsafe_allow_html=True)
    c=conn(); logs=pd.read_sql_query("SELECT ts,user,role,action,module,detail,severity FROM audit ORDER BY id DESC",c); c.close()
    st.dataframe(logs,use_container_width=True,hide_index=True)
    st.download_button("Descargar bitácora CSV",logs.to_csv(index=False).encode("utf-8-sig"),"bitacora_auditoria.csv","text/csv")
    st.caption("La bitácora SQLite de esta versión es demostrativa y no es inmutable ni constituye un repositorio de auditoría resistente a manipulación.")


elif menu=="Administración de usuarios":
    st.markdown("<div class='section'>GESTIÓN DE IDENTIDADES Y PRIVILEGIOS</div>", unsafe_allow_html=True)

    if user["role"] != "Administrador":
        st.error("Acceso reservado a Administración.")
    else:
        st.subheader("USUARIOS REGISTRADOS EN GOOGLE SHEETS")

        try:
            result = sheets_api("list_users")
            users_data = result.get("users", [])

            if users_data:
                visible = [
                    {
                        "Usuario": x.get("username", ""),
                        "Nombre": x.get("full_name", ""),
                        "Correo": x.get("email", ""),
                        "Rol": x.get("role", ""),
                        "Activo": x.get("active", False)
                    }
                    for x in users_data
                ]
                st.dataframe(pd.DataFrame(visible), use_container_width=True, hide_index=True)
            else:
                st.info("Todavía no hay usuarios registrados en Google Sheets.")

        except Exception as e:
            st.error(f"No se pudo consultar Google Sheets: {e}")

        st.divider()
        st.subheader("CREAR NUEVA CUENTA")

        with st.form("newuser"):
            u = st.text_input("Nombre de usuario")
            n = st.text_input("Nombre completo")
            email = st.text_input("Correo electrónico")
            role = st.selectbox(
                "Rol",
                ["Responsable de becas", "Evaluador", "Revisor", "Auditor", "Postulante"]
            )
            pw = st.text_input("Contraseña inicial (12 caracteres mínimo)", type="password")
            ok = st.form_submit_button("CREAR CUENTA")

        if ok:
            if not u.strip() or not n.strip() or not email.strip() or len(pw) < 12:
                st.error("Complete todos los campos. La contraseña debe tener al menos 12 caracteres.")
            else:
                try:
                    sheets_api(
                        "create_user",
                        username=u.strip(),
                        full_name=n.strip(),
                        email=email.strip(),
                        role=role,
                        pw_hash=hash_pw(pw)
                    )
                    log_event(
                        user["username"],
                        user["role"],
                        "ALTA DE USUARIO",
                        "IDENTIDADES",
                        f"{u.strip()} / {role}"
                    )
                    st.success("Cuenta creada correctamente en Google Sheets.")
                    st.rerun()
                except Exception as e:
                    st.error(f"No se pudo crear la cuenta: {e}")

        st.divider()
        st.subheader("ACTIVAR O DESACTIVAR CUENTAS")

        with st.form("change_status"):
            target = st.text_input("Nombre de usuario de la cuenta")
            active = st.selectbox("Estado de la cuenta", ["Desactivar", "Activar"])
            change = st.form_submit_button("APLICAR CAMBIO")

        if change:
            if not target.strip():
                st.error("Escriba el nombre de usuario.")
            else:
                try:
                    sheets_api(
                        "set_active",
                        username=target.strip(),
                        active=(active == "Activar")
                    )
                    log_event(
                        user["username"],
                        user["role"],
                        "CAMBIO DE ESTADO",
                        "IDENTIDADES",
                        f"{target.strip()} / {active}"
                    )
                    st.success("Estado actualizado en Google Sheets.")
                    st.rerun()
                except Exception as e:
                    st.error(f"No se pudo actualizar la cuenta: {e}")

elif menu=="Dictamen del caso":
    st.markdown("<div class='section'>DICTAMEN JURÍDICO INTEGRAL · ABOGADOS DEL DIABLO</div>",unsafe_allow_html=True)
    st.subheader("I. Problema jurídico central")
    st.write("Determinar si la institución puede sostener la adjudicación de 25 becas cuando el procedimiento automatizado utilizó fuentes no transparentadas, produjo una atribución errónea de deuda, aplicó una penalización territorial no justificada, recibió validación humana insuficiente y terminó asociado a una divulgación no autorizada de datos.")
    st.subheader("II. Hechos acreditados por el supuesto")
    for x in ["Se convocó a 120 postulantes para 25 becas de manutención.","Natalia fue rechazada por una coincidencia aproximada con una deuda de persona distinta.","Tres zonas periféricas recibieron una reducción uniforme sin justificación específica aportada.","El comité revisó manualmente diez expedientes y confirmó los restantes por presión del cronograma.","Un auxiliar entregó una copia con datos personales y se publicaron 18 filas con nombres visibles.","La empresa invoca confidencialidad comercial, pero acepta describir variables."]:
        st.write("• "+x)
    st.subheader("III. Hechos no demostrados / extremos pendientes")
    for x in ["No se ha probado que el parentesco de dos expedientes generara trato favorable.","No se conoce el peso real de cada variable ni el impacto causal sobre el orden final.","No se conoce la identidad de todos los destinatarios de la base descargada.","No se conoce si existía una base jurídica o autorización suficiente para cada fuente externa.","No se ha establecido aún el efecto de corregir todos los errores sobre las 25 adjudicaciones."]:
        st.write("• "+x)
    st.subheader("IV. Análisis jurídico")
    st.write("**Debido proceso y motivación:** una etiqueta automatizada no reemplaza una explicación individual, verificable y susceptible de contradicción. La revisión humana debe ser real, competente y documentada.")
    st.write("**Identidad y calidad de datos:** la coincidencia aproximada no basta para atribuir deuda. Corresponde bloquear el efecto adverso, cotejar identificadores fiables, rectificar el expediente y recalcular el resultado.")
    st.write("**Igualdad y razonabilidad:** domicilio como variable puede operar como proxy. La institución debe acreditar finalidad legítima, pertinencia empírica, proporcionalidad, ausencia de alternativas menos lesivas y evaluación de impacto.")
    st.write("**Protección de datos:** la denuncia no legitima publicar direcciones, ingresos o referencias de salud. La difusión de 18 filas exige contención, preservación de evidencia, determinación de responsabilidades y medidas para proteger a titulares.")
    st.write("**Conflicto de interés:** el vínculo familiar activa deberes de transparencia y control, pero no permite presumir favoritismo sin prueba.")
    st.write("**Transparencia algorítmica:** la confidencialidad comercial no debería impedir entregar información suficiente para auditar variables, pesos, reglas, tasas de error y efectos de corrección, sin exigir necesariamente la publicación indiscriminada del código fuente.")
    st.subheader("V. Medidas recomendadas")
    measures=["Suspender los efectos de la alerta de identidad de Natalia y realizar verificación individual con identificadores inequívocos.","Entregar explicación individual de variables, fuentes, reglas, puntajes y vías de revisión.","Recalcular los 120 expedientes con datos rectificados y criterios publicados; conservar versión anterior y nueva.","Auditar la penalización territorial y retirarla provisionalmente mientras no exista justificación técnica y jurídica.","Revisar los 110 expedientes no verificados; establecer revisión humana reforzada antes de consolidar resultados.","Preservar la buena fe de becarios adjudicados; no retirar automáticamente beneficios sin procedimiento individual y fundamento normativo.","Contener la filtración, restringir copias, identificar accesos/destinatarios y evaluar medidas de reparación.","Exigir al proveedor documentación técnica suficiente para auditoría y cláusulas de cooperación, sin divulgar secretos innecesarios.","Publicar resultados anonimizados, metodología y vías de impugnación."]
    for i,x in enumerate(measures,1): st.write(f"**{i}.** {x}")
    st.subheader("VI. Conclusión provisional")
    st.success("La adjudicación no debería considerarse definitivamente validada hasta completar una auditoría reproducible, corregir datos inexactos, revisar criterios territoriales y habilitar contradicción efectiva. La corrección debe proteger también a quienes recibieron la beca de buena fe.")
    st.caption("Dictamen académico preliminar. No sustituye asesoramiento legal ni decisión de autoridad competente. Verificar texto vigente de normas y reglamentos internos antes de emitir conclusiones definitivas.")

st.divider()
st.caption("ABOGADOS DEL DIABLO · BECAS IA · Plataforma académica de simulación y auditoría · Datos ficticios · No constituye sistema oficial de UNIFRANZ.")
