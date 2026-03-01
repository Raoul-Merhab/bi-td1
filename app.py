import streamlit as st
import pandas as pd
import plotly.express as px
import os

# ==========================================
# CONFIGURATION ET GESTION D'ÉTAT
# ==========================================
st.set_page_config(page_title="Analyse BI Multi-Datasets", page_icon="📈", layout="wide")

# Initialisation de la mémoire pour le changement de dataset
if 'current_dataset' not in st.session_state:
    st.session_state['current_dataset'] = "📊 Données de Vente (Nettoyées)"

st.title("📈 Outil d'Analyse BI & Reporting")

DATASETS = {
    "📊 Données de Vente (Nettoyées)": "data/clean_vente.csv",
    "🛒 Données d'Achat (Nettoyées)": "data/clean_achat.csv",
    "🔗 Synthèse Marges (Fusion CMUP)": "data/fusion_data.csv"
}

st.sidebar.header("📂 1. Source des données")
selected_dataset_name = st.sidebar.radio("Choisissez le dataset :", list(DATASETS.keys()))

# --- AUTO-RESET DES FILTRES ---
# Si l'utilisateur clique sur un nouveau dataset, on vide tout l'historique des filtres
if selected_dataset_name != st.session_state['current_dataset']:
    for key in list(st.session_state.keys()):
        if key != 'current_dataset':
            del st.session_state[key]
    st.session_state['current_dataset'] = selected_dataset_name
    st.rerun() # Rafraîchissement instantané

selected_file = DATASETS[selected_dataset_name]

@st.cache_data
def load_data(file_path):
    if not os.path.exists(file_path):
        return pd.DataFrame()
    try:
        df = pd.read_csv(file_path)
        for col in df.columns:
            if 'date' in col.lower():
                try: df[col] = pd.to_datetime(df[col])
                except: pass
            elif 'mois' in col.lower() or 'annee' in col.lower():
                try: df[col] = df[col].astype('Int64')
                except: pass
        return df
    except Exception as e:
        st.error(f"⚠️ Erreur lors du chargement : {e}")
        return pd.DataFrame()

df = load_data(selected_file)

if df.empty:
    st.error(f"⚠️ Fichier '{selected_file}' introuvable. Avez-vous exécuté 'python main.py' ?")
else:
    # ==========================================
    # FILTRES DYNAMIQUES
    # ==========================================
    st.sidebar.divider()
    st.sidebar.header("🔍 2. Filtres Dynamiques")
    if st.sidebar.button("🔄 Réinitialiser tous les filtres", type="primary"):
        for key in list(st.session_state.keys()):
            if key != 'current_dataset': del st.session_state[key]
        st.rerun()

    df_filtered = df.copy()
    
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            valid_dates = df[col].dropna()
            if not valid_dates.empty:
                min_date, max_date = valid_dates.min().date(), valid_dates.max().date()
                date_range = st.sidebar.date_input(f"📅 Période ({col})", value=(min_date, max_date), key=f"date_{col}")
                if len(date_range) == 2:
                    df_filtered = df_filtered[(df_filtered[col].dt.date >= date_range[0]) & (df_filtered[col].dt.date <= date_range[1])]
        elif pd.api.types.is_numeric_dtype(df[col]):
            min_val, max_val = float(df[col].min()), float(df[col].max())
            if min_val < max_val: 
                val_range = st.sidebar.slider(f"🔢 {col}", min_value=min_val, max_value=max_val, value=(min_val, max_val), key=f"num_{col}")
                df_filtered = df_filtered[(df_filtered[col] >= val_range[0]) & (df_filtered[col] <= val_range[1])]
        else:
            unique_vals = df[col].dropna().unique()
            if 0 < len(unique_vals) < 100:
                selected_vals = st.sidebar.multiselect(f"🏷️ {col}", options=unique_vals, default=[], key=f"cat_{col}")
                if selected_vals:
                    df_filtered = df_filtered[df_filtered[col].isin(selected_vals)]

    # ==========================================
    # ALERTES INTELLIGENTES (Vue Fusion Uniquement)
    # ==========================================
    if "Fusion" in selected_dataset_name:
        # Vérification si les colonnes existent bien
        if 'Quantite_Totale_Achetee' in df_filtered.columns and 'Quantite_Totale_Vendue' in df_filtered.columns:
            achetes_non_vendus = df_filtered[(df_filtered['Quantite_Totale_Achetee'] > 0) & (df_filtered['Quantite_Totale_Vendue'] == 0)]
            vendus_non_achetes = df_filtered[(df_filtered['Quantite_Totale_Vendue'] > 0) & (df_filtered['Quantite_Totale_Achetee'] == 0)]
            
            if not achetes_non_vendus.empty or not vendus_non_achetes.empty:
                st.subheader("⚠️ Alertes de Stock et Anomalies")
                alert_cols = st.columns(2)
                
                if not achetes_non_vendus.empty:
                    alert_cols[0].warning(f"📦 **{len(achetes_non_vendus)} produit(s) acheté(s) mais jamais vendu(s)** (Stock dormant).")
                    with alert_cols[0].expander("Voir les produits dormants"):
                        st.dataframe(achetes_non_vendus[['Code Produit', 'Produit', 'Quantite_Totale_Achetee', 'Total_Montant_HT_Achat', 'Stock_Theorique_Restant']], width='stretch')
                
                if not vendus_non_achetes.empty:
                    alert_cols[1].error(f"🚨 **{len(vendus_non_achetes)} produit(s) vendu(s) sans trace d'achat** (Anomalie).")
                    with alert_cols[1].expander("Voir les anomalies"):
                        st.dataframe(vendus_non_achetes[['Code Produit', 'Produit', 'Quantite_Totale_Vendue', 'Total_Montant_HT_Vente']], width='stretch')
                st.divider()

    # ==========================================
    # AFFICHAGE DES KPIS GLOBAUX
    # ==========================================
    st.subheader(f"📊 Indicateurs Globaux - {selected_dataset_name.split(' ')[1]}")
    num_cols = df_filtered.select_dtypes(include=['number']).columns.tolist()
    cat_cols = df_filtered.columns.tolist() 

    if "Vente" in selected_dataset_name and 'Montant HT' in df_filtered.columns:
        k1, k2, k3 = st.columns(3)
        ca_total = df_filtered['Montant HT'].sum()
        k1.metric("Lignes (Transactions)", f"{len(df_filtered):,}")
        k2.metric("Chiffre d'Affaires Total (HT)", f"{ca_total:,.2f} DA")
        if 'Qté' in df_filtered.columns: k3.metric("Quantité Totale Vendue", f"{df_filtered['Qté'].sum():,.2f}")
            
    elif "Fusion" in selected_dataset_name:
        k1, k2, k3, k4 = st.columns(4)
        prix_achat_total = df_filtered['Total_Montant_HT_Achat'].sum() if 'Total_Montant_HT_Achat' in df_filtered.columns else 0
        prix_vente_total = df_filtered['Total_Montant_HT_Vente'].sum() if 'Total_Montant_HT_Vente' in df_filtered.columns else 0
        
        # On utilise directement la colonne pré-calculée par le processing
        marge_totale = df_filtered['Marge_Globale'].sum() if 'Marge_Globale' in df_filtered.columns else 0
        pourcentage_gagne = (marge_totale / prix_vente_total * 100) if prix_vente_total > 0 else 0
        
        k1.metric("Prix Achat Total (Stock entré)", f"{prix_achat_total:,.2f} DA")
        k2.metric("Prix Vente Total (CA Généré)", f"{prix_vente_total:,.2f} DA")
        k3.metric("Marge Nette Globale", f"{marge_totale:,.2f} DA")
        k4.metric("Rentabilité (Marge / CA)", f"{pourcentage_gagne:.2f} %")
            
    elif "Achat" in selected_dataset_name and 'Montant HT' in df_filtered.columns:
        k1, k2, k3 = st.columns(3)
        depenses = df_filtered['Montant HT'].sum()
        k1.metric("Lignes (Transactions)", f"{len(df_filtered):,}")
        k2.metric("Dépenses Totales (Achats HT)", f"{depenses:,.2f} DA")
        if 'QTY' in df_filtered.columns: k3.metric("Quantité Totale Achetée", f"{df_filtered['QTY'].sum():,.2f}")
    else:
        st.columns(1)[0].metric("Lignes affichées", f"{len(df_filtered):,}")

    with st.expander(f"👁️ Voir la base de données brute ({len(df_filtered)} lignes)", expanded=False):
        st.dataframe(df_filtered, width='stretch')

    # ==========================================
    # GÉNÉRATEUR DE GRAPHIQUES
    # ==========================================
    st.divider()
    st.subheader("⚙️ Créateur de Graphiques Multi-Dimensions")
    
    with st.form("graph_form"):
        c1, c2, c3 = st.columns(3)
        with c1:
            chart_type = st.selectbox("1. Type de graphique", ["Barres", "Ligne (Courbe)", "Secteurs (Pie Chart)", "Nuage de points"])
            x_col = st.selectbox("2. Axe X", cat_cols, index=0)
        with c2:
            y_col = st.selectbox("3. Axe Y (Valeurs)", num_cols, index=0 if num_cols else None)
            agg_func = st.selectbox("4. Calcul", ["Somme", "Moyenne", "Compte (Nombre)"])
        with c3:
            color_by = st.selectbox("5. Segmenter par", ["Aucun"] + cat_cols, index=0)
            st.markdown("<br>", unsafe_allow_html=True) 
            submit_btn = st.form_submit_button("🚀 Générer le graphique", width='stretch')

    if submit_btn and y_col:
        group_cols = [x_col] if color_by == "Aucun" else [x_col, color_by]
        color_param = color_by if color_by != "Aucun" else None
        
        if chart_type != "Nuage de points":
            if agg_func == "Somme": df_plot = df_filtered.groupby(group_cols, as_index=False)[y_col].sum()
            elif agg_func == "Moyenne": df_plot = df_filtered.groupby(group_cols, as_index=False)[y_col].mean()
            else: 
                df_plot = df_filtered.groupby(group_cols, as_index=False)[y_col].count()
                df_plot.rename(columns={y_col: "Occurrences"}, inplace=True)
                y_col = "Occurrences"
            if chart_type == "Ligne (Courbe)": df_plot = df_plot.sort_values(by=x_col)
            title = f"{agg_func} de {y_col} par {x_col}"
        else:
            df_plot = df_filtered 
            title = f"Dispersion : {y_col} vs {x_col}"

        if color_param: title += f" (par {color_param})"

        if chart_type == "Barres": fig = px.bar(df_plot, x=x_col, y=y_col, color=color_param, barmode='group', title=title)
        elif chart_type == "Ligne (Courbe)": fig = px.line(df_plot, x=x_col, y=y_col, color=color_param, markers=True, title=title)
        elif chart_type == "Secteurs (Pie Chart)": fig = px.pie(df_plot, names=x_col, values=y_col, title=title)
        elif chart_type == "Nuage de points": fig = px.scatter(df_plot, x=x_col, y=y_col, color=color_param, title=title)

        st.plotly_chart(fig, width='stretch')