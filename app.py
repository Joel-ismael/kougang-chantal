import streamlit as st
import pandas as pd
import sqlite3
import hashlib
import plotly.express as px
from datetime import datetime
import re

# --- CONFIGURATION DE LA PAGE ---
st.set_page_config(page_title="Chantal - Immo Pro", page_icon="🏢", layout="wide")

# Masquage des menus Streamlit pour un rendu professionnel
st.markdown("""
    <style>
    #MainMenu {visibility: hidden;}
    header {visibility: hidden;}
    footer {visibility: hidden;}
    .stAppDeployButton {display:none;}
    </style>
    """, unsafe_allow_html=True)

# --- PARAMÈTRES TECHNIQUES ---
PAYS_CONFIG = {
    "Cameroun": {"code": "+237", "regex": r"^\d{9}$"},
    "Sénégal": {"code": "+221", "regex": r"^\d{9}$"},
    "Côte d'Ivoire": {"code": "+225", "regex": r"^\d{10}$"},
    "France": {"code": "+33", "regex": r"^\d{9}$"},
    "Canada": {"code": "+1", "regex": r"^\d{10}$"}
}

CATEGORIES_BIENS = ["Appartement", "Villa", "Studio", "Bureau", "Terrain", "Entrepôt", "Commerce"]

# --- GESTION DE LA BASE DE DONNÉES ---
def init_db():
    conn = sqlite3.connect('chantal_immo_v2.db', check_same_thread=False)
    c = conn.cursor()
    # Table des utilisateurs
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                email TEXT PRIMARY KEY, nom TEXT, prenom TEXT, 
                phone TEXT, password TEXT, sex TEXT, pays TEXT)''')
    # Table des données immobilières (Champs Pros)
    c.execute('''CREATE TABLE IF NOT EXISTS immo_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT, user_email TEXT, date_saisie TEXT, 
                titre TEXT, categorie TEXT, prix REAL, ville TEXT, quartier TEXT,
                etat_bien TEXT, surface REAL, nb_pieces INTEGER, contact_proprio TEXT, 
                commission_pct REAL, statut TEXT, notes TEXT)''')
    conn.commit()
    return conn, c

conn, c = init_db()

def hash_pwd(pwd):
    return hashlib.sha256(str.encode(pwd)).hexdigest()

# --- INITIALISATION DE LA SESSION ---
if 'auth' not in st.session_state:
    st.session_state.auth = False
    st.session_state.user = None
if 'signup_success' not in st.session_state:
    st.session_state.signup_success = False

# --- LOGIQUE DE NAVIGATION ---
def main():
    if not st.session_state.auth:
        show_auth_page()
    else:
        show_main_app()

# --- PAGE D'AUTHENTIFICATION (CONNEXION / INSCRIPTION) ---
def show_auth_page():
    st.title("🏢 Chantal : Gestion Immobilière & Prospection")
    
    if st.session_state.signup_success:
        st.success("🎉 Compte créé avec succès !")
        if st.button("Cliquez ici pour continuer vers la connexion"):
            st.session_state.signup_success = False
            st.rerun()
        return

    tab_login, tab_signup = st.tabs(["🔑 Se Connecter", "📝 S'inscrire"])

    with tab_signup:
        with st.form("form_inscription"):
            st.subheader("Créer un compte professionnel")
            col1, col2 = st.columns(2)
            with col1:
                s_nom = st.text_input("Nom")
                s_pre = st.text_input("Prénom")
                s_em = st.text_input("Adresse Email")
                s_sex = st.selectbox("Sexe", ["Masculin", "Féminin"])
            with col2:
                s_pa = st.selectbox("Pays / Nationalité", list(PAYS_CONFIG.keys()))
                st.info(f"Indicatif : {PAYS_CONFIG[s_pa]['code']}")
                s_ph = st.text_input("Numéro (sans indicatif)")
                s_pw = st.text_input("Mot de passe", type='password')
            
            if st.form_submit_button("S'inscrire"):
                if s_em and s_pw and re.match(PAYS_CONFIG[s_pa]["regex"], s_ph):
                    try:
                        full_phone = f"{PAYS_CONFIG[s_pa]['code']} {s_ph}"
                        c.execute('INSERT INTO users VALUES (?,?,?,?,?,?,?)', 
                                 (s_em, s_nom, s_pre, full_phone, hash_pwd(s_pw), s_sex, s_pa))
                        conn.commit()
                        st.session_state.signup_success = True
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error("Cet email est déjà utilisé.")
                else:
                    st.error("Vérifiez vos informations (le numéro doit correspondre au format du pays).")

    with tab_login:
        with st.form("form_connexion"):
            l_nom = st.text_input("Nom")
            l_pre = st.text_input("Prénom")
            l_pw = st.text_input("Mot de passe", type='password')
            if st.form_submit_button("Se connecter"):
                c.execute('SELECT * FROM users WHERE nom=? AND prenom=? AND password=?', 
                         (l_nom, l_pre, hash_pwd(l_pw)))
                user = c.fetchone()
                if user:
                    st.session_state.auth = True
                    st.session_state.user = list(user)
                    st.rerun()
                else:
                    st.error("Nom, Prénom ou Mot de passe incorrect.")

# --- CONTENU PRINCIPAL DE L'APPLICATION ---
def show_main_app():
    u_email = st.session_state.user[0]
    
    # Barre Latérale
    st.sidebar.title("🚀 Chantal")
    st.sidebar.caption("Gestion Immobilière et de la Prospection")
    st.sidebar.write(f"Connecté : **{st.session_state.user[1]} {st.session_state.user[2]}**")
    st.sidebar.divider()
    
    menu = st.sidebar.selectbox("Navigation", ["📥 Saisie de Biens", "📊 Analyses BI", "👤 Mon Profil", "🔒 Déconnexion"])

    if menu == "🔒 Déconnexion":
        st.session_state.auth = False
        st.session_state.user = None
        st.rerun()

    elif menu == "👤 Mon Profil":
        st.header("Modifier mes informations")
        c.execute('SELECT * FROM users WHERE email=?', (u_email,))
        curr = c.fetchone()
        with st.form("edit_profile"):
            col1, col2 = st.columns(2)
            n_nom = col1.text_input("Nom", value=curr[1])
            n_pre = col1.text_input("Prénom", value=curr[2])
            n_em = col1.text_input("Email (identifiant)", value=curr[0], disabled=True)
            n_ph = col2.text_input("Téléphone", value=curr[3])
            n_pw = st.text_input("Nouveau mot de passe (laisser vide pour inchangé)", type='password')
            if st.form_submit_button("Sauvegarder mon profil"):
                pw_final = hash_pwd(n_pw) if n_pw else curr[4]
                c.execute('UPDATE users SET nom=?, prenom=?, phone=?, password=? WHERE email=?', 
                         (n_nom, n_pre, n_ph, pw_final, u_email))
                conn.commit()
                st.success("Profil mis à jour !")

    elif menu == "📥 Saisie de Biens":
        t_saisie, t_gestion = st.tabs(["➕ Nouveau Bien", "🛠️ Historique & Modification"])
        
        with t_saisie:
            with st.form("immo_form", clear_on_submit=True):
                st.subheader("Identification du Bien")
                col1, col2 = st.columns(2)
                titre = col1.text_input("Nom / Référence du Bien")
                cat = col2.selectbox("Catégorie", CATEGORIES_BIENS)
                
                col3, col4, col5 = st.columns(3)
                prix = col3.number_input("Prix de vente / Loyer (FCFA)", min_value=0.0)
                ville = col4.text_input("Ville")
                quartier = col5.text_input("Quartier")
                
                st.divider()
                st.subheader("Détails Techniques")
                col6, col7, col8 = st.columns(3)
                surf = col6.number_input("Surface (m²)", min_value=0.0)
                pieces = col7.number_input("Pièces", min_value=1, step=1)
                etat = col8.selectbox("État", ["Neuf", "Bon état", "À rénover", "Travaux lourds"])
                
                col9, col10 = st.columns(2)
                contact = col9.text_input("Contact Propriétaire")
                comm = col10.slider("Commission (%)", 0.0, 20.0, 5.0)
                
                statut = st.selectbox("Statut", ["À vendre", "À louer", "Sous compromis", "Vendu", "Loué"])
                notes = st.text_area("Observations prospection")
                
                if st.form_submit_button("🚀 Enregistrer le Bien"):
                    c.execute('''INSERT INTO immo_records (user_email, date_saisie, titre, categorie, prix, ville, 
                                 quartier, etat_bien, surface, nb_pieces, contact_proprio, commission_pct, statut, notes) 
                                 VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                             (u_email, datetime.now().strftime("%d/%m/%Y"), titre, cat, prix, ville, 
                              quartier, etat, surf, pieces, contact, comm, statut, notes))
                    conn.commit()
                    st.success("Bien enregistré avec succès !")

        with t_gestion:
            df = pd.read_sql_query('SELECT * FROM immo_records WHERE user_email=?', conn, params=(u_email,))
            if not df.empty:
                st.dataframe(df, use_container_width=True)
                st.divider()
                st.subheader("Modifier / Supprimer un enregistrement")
                edit_id = st.selectbox("ID du bien à gérer", df['id'].tolist())
                row = df[df['id'] == edit_id].iloc[0]
                
                with st.form("edit_immo"):
                    c_a, c_b = st.columns(2)
                    up_titre = c_a.text_input("Titre", value=row['titre'])
                    up_prix = c_b.number_input("Prix", value=float(row['prix']))
                    up_statut = st.selectbox("Statut", ["À vendre", "À louer", "Sous compromis", "Vendu", "Loué"], 
                                             index=["À vendre", "À louer", "Sous compromis", "Vendu", "Loué"].index(row['statut']))
                    up_notes = st.text_area("Notes", value=row['notes'])
                    
                    b1, b2 = st.columns(2)
                    if b1.form_submit_button("💾 Mettre à jour"):
                        c.execute('UPDATE immo_records SET titre=?, prix=?, statut=?, notes=? WHERE id=?', 
                                 (up_titre, up_prix, up_statut, up_notes, edit_id))
                        conn.commit()
                        st.rerun()
                    if b2.form_submit_button("🗑️ Supprimer l'enregistrement"):
                        c.execute('DELETE FROM immo_records WHERE id=?', (edit_id,))
                        conn.commit()
                        st.rerun()
            else:
                st.info("Aucune donnée.")

    elif menu == "📊 Analyses BI":
        st.header("Analyses du Portefeuille")
        df = pd.read_sql_query('SELECT * FROM immo_records WHERE user_email=?', conn, params=(u_email,))
        if not df.empty:
            m1, m2, m3 = st.columns(3)
            m1.metric("Total Biens", len(df))
            m2.metric("Valeur Portefeuille", f"{df['prix'].sum():,.0f} FCFA")
            m3.metric("Moyenne Surface", f"{df['surface'].mean():.1f} m²")
            
            st.divider()
            col_l, col_r = st.columns(2)
            with col_l:
                st.subheader("Répartition par Catégorie (%)")
                fig_pie = px.pie(df, names='categorie', values='id', hole=0.4, 
                                 color_discrete_sequence=px.colors.sequential.RdBu)
                fig_pie.update_traces(textinfo='percent+label')
                st.plotly_chart(fig_pie, use_container_width=True)
            with col_r:
                st.subheader("Volume Financier par Ville")
                fig_bar = px.bar(df, x='ville', y='prix', color='categorie', barmode='group')
                st.plotly_chart(fig_bar, use_container_width=True)
        else:
            st.warning("Veuillez saisir des données.")

if __name__ == '__main__':
    main()