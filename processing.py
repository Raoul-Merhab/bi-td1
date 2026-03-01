import pandas as pd
import numpy as np
import os

def extract_float(value):
    """Extrait proprement un nombre depuis une chaîne (ex: '1 234,56' -> 1234.56)."""
    if pd.isna(value):
        return 0.0
    cleaned_value = str(value).replace(' ', '').replace(',', '.')
    try:
        return float(cleaned_value)
    except ValueError:
        return 0.0

def concat_strings(series):
    """Concatène les chaînes en évitant les doublons et les valeurs vides."""
    valeurs = series.dropna().astype(str).unique()
    valeurs = [v for v in valeurs if v.strip() != '' and v.lower() != 'nan']
    return ', '.join(valeurs) if valeurs else "Non renseigné"

def process_vente(input_file, output_file):
    print(f"🔄 Traitement des ventes : {input_file}...")
    try:
        df = pd.read_csv(input_file)
        df.columns = df.columns.str.strip()
        
        # Création des colonnes dérivées si les sources existent
        if 'Num.CMD' in df.columns: df['TypeVente'] = df['Num.CMD'].astype(str).str.split('/').str[0]
        if 'Code Produit' in df.columns: df['Categorie'] = df['Code Produit'].astype(str).str.split('.').str[0]
        if 'Client' in df.columns: df['Forme Juridique Client'] = df['Client'].astype(str).str.split(' ').str[0]
        if 'Adresse' in df.columns: df['Wilaya'] = df['Adresse'].astype(str).str.split(',').str[-1].str.strip()
        
        if 'Date.CMD' in df.columns:
            df['Date.CMD'] = pd.to_datetime(df['Date.CMD'], errors='coerce')
            df['Mois'] = df['Date.CMD'].dt.month.astype('Int64')
            df['Annee'] = df['Date.CMD'].dt.year.astype('Int64')

        # Conversion des montants et quantités en nombres
        colonnes_a_ignorer = ['Forme Juridique Client', 'Wilaya', 'Client', 'Adresse', 'Date.CMD', 'Num.CMD', 'Code Produit', 'Produit', 'TypeVente', 'Categorie']
        for col in df.columns:
            if col not in colonnes_a_ignorer and df[col].dtype == 'object':
                df[col] = df[col].apply(extract_float)
            
        df.to_csv(output_file, index=False)
        print("✅ Ventes terminées.")
        return True
    except Exception as e:
        print(f"❌ Erreur Vente : {e}")
        return False

def process_achat(input_file, output_file):
    print(f"🔄 Traitement des achats : {input_file}...")
    try:
        df = pd.read_csv(input_file)
        df.columns = df.columns.str.strip()
        
        if 'Num.CMD' in df.columns: df['TypeAchat'] = df['Num.CMD'].astype(str).str.split('/').str[0]
        if 'Code Produit' in df.columns: df['TypeProduit'] = df['Code Produit'].astype(str).str.split('.').str[0]
        if 'Fournisseur' in df.columns: df['Forme Juridique Client'] = df['Fournisseur'].astype(str).str.split(' ').str[0]
        
        if 'Date.CMD' in df.columns:
            df['Date.CMD'] = pd.to_datetime(df['Date.CMD'], errors='coerce')
            df['Mois'] = df['Date.CMD'].dt.month.astype('Int64')
            df['Annee'] = df['Date.CMD'].dt.year.astype('Int64')

        colonnes_a_ignorer = ['Forme Juridique Client', 'Fournisseur', 'Produit', 'TypeAchat', 'TypeProduit', 'Date.CMD', 'Num.CMD', 'Code Produit']
        for col in df.columns:
            if col not in colonnes_a_ignorer and df[col].dtype == 'object':
                df[col] = df[col].apply(extract_float)
            
        df.to_csv(output_file, index=False)
        print("✅ Achats terminés.")
        return True
    except Exception as e:
        print(f"❌ Erreur Achat : {e}")
        return False

def merge_datasets(input_vente, input_achat, output_fusion):
    print("🔗 Création du dictionnaire de données fusionné (1 ligne = 1 Produit)...")
    try:
        df_vente = pd.read_csv(input_vente)
        df_achat = pd.read_csv(input_achat)

        # ---------------------------------------------------------
        # 1. AGRÉGATION DES ACHATS (Par Code Produit)
        # ---------------------------------------------------------
        agg_dict_achat = {}
        if 'Produit' in df_achat.columns: agg_dict_achat['Produit'] = 'first'
        if 'QTY' in df_achat.columns: agg_dict_achat['QTY'] = 'sum'
        if 'Montant HT' in df_achat.columns: agg_dict_achat['Montant HT'] = 'sum'
        if 'Fournisseur' in df_achat.columns: agg_dict_achat['Fournisseur'] = concat_strings
        if 'Num.CMD' in df_achat.columns: agg_dict_achat['Num.CMD'] = concat_strings

        agg_achat = df_achat.groupby('Code Produit', as_index=False).agg(agg_dict_achat)
        
        # Renommage propre pour l'Achat
        rename_achat = {
            'QTY': 'Quantite_Totale_Achetee',
            'Montant HT': 'Total_Montant_HT_Achat',
            'Fournisseur': 'Liste_Fournisseurs',
            'Num.CMD': 'Liste_CMD_Achats'
        }
        agg_achat.rename(columns={k: v for k, v in rename_achat.items() if k in agg_achat.columns}, inplace=True)

        # Calcul CMUP Achat
        if 'Total_Montant_HT_Achat' in agg_achat.columns and 'Quantite_Totale_Achetee' in agg_achat.columns:
            agg_achat['CMUP_Achat'] = np.where(agg_achat['Quantite_Totale_Achetee'] > 0, 
                                               agg_achat['Total_Montant_HT_Achat'] / agg_achat['Quantite_Totale_Achetee'], 0)

        # ---------------------------------------------------------
        # 2. AGRÉGATION DES VENTES (Par Code Produit)
        # ---------------------------------------------------------
        agg_dict_vente = {}
        if 'Produit' in df_vente.columns: agg_dict_vente['Produit'] = 'first'
        if 'Categorie' in df_vente.columns: agg_dict_vente['Categorie'] = 'first'
        if 'Qté' in df_vente.columns: agg_dict_vente['Qté'] = 'sum'
        if 'Montant HT' in df_vente.columns: agg_dict_vente['Montant HT'] = 'sum'
        if 'Client' in df_vente.columns: agg_dict_vente['Client'] = concat_strings
        if 'Wilaya' in df_vente.columns: agg_dict_vente['Wilaya'] = concat_strings
        if 'Num.CMD' in df_vente.columns: agg_dict_vente['Num.CMD'] = concat_strings

        agg_vente = df_vente.groupby('Code Produit', as_index=False).agg(agg_dict_vente)

        # Renommage propre pour la Vente
        rename_vente = {
            'Qté': 'Quantite_Totale_Vendue',
            'Montant HT': 'Total_Montant_HT_Vente',
            'Client': 'Liste_Clients',
            'Wilaya': 'Liste_Wilayas_Vente',
            'Num.CMD': 'Liste_CMD_Ventes'
        }
        agg_vente.rename(columns={k: v for k, v in rename_vente.items() if k in agg_vente.columns}, inplace=True)

        # Calcul Prix Vente Moyen
        if 'Total_Montant_HT_Vente' in agg_vente.columns and 'Quantite_Totale_Vendue' in agg_vente.columns:
            agg_vente['Prix_Vente_Moyen'] = np.where(agg_vente['Quantite_Totale_Vendue'] > 0, 
                                                     agg_vente['Total_Montant_HT_Vente'] / agg_vente['Quantite_Totale_Vendue'], 0)

        # ---------------------------------------------------------
        # 3. FUSION ET CALCUL DES KPIs GLOBAUX
        # ---------------------------------------------------------
        df_final = pd.merge(agg_achat, agg_vente, on='Code Produit', how='outer', suffixes=('_Achat', '_Vente'))
        
        # Consolider la colonne "Produit" (si acheté mais pas vendu, ou inversement)
        if 'Produit_Achat' in df_final.columns and 'Produit_Vente' in df_final.columns:
            df_final['Produit'] = df_final['Produit_Achat'].fillna(df_final['Produit_Vente'])
            df_final.drop(columns=['Produit_Achat', 'Produit_Vente'], inplace=True)
        elif 'Produit_Achat' in df_final.columns:
            df_final.rename(columns={'Produit_Achat': 'Produit'}, inplace=True)
        elif 'Produit_Vente' in df_final.columns:
            df_final.rename(columns={'Produit_Vente': 'Produit'}, inplace=True)

        # Remplir les valeurs manquantes (0 pour les chiffres, texte par défaut pour les strings)
        colonnes_numeriques = df_final.select_dtypes(include=[np.number]).columns
        df_final[colonnes_numeriques] = df_final[colonnes_numeriques].fillna(0)
        df_final.fillna("Non renseigné", inplace=True)

        # --- CALCUL DES KPIs MÉTIERS ---
        if 'Quantite_Totale_Achetee' in df_final.columns and 'Quantite_Totale_Vendue' in df_final.columns:
            df_final['Stock_Theorique_Restant'] = df_final['Quantite_Totale_Achetee'] - df_final['Quantite_Totale_Vendue']

        if 'Prix_Vente_Moyen' in df_final.columns and 'CMUP_Achat' in df_final.columns:
            # Marge unitaire (uniquement calculée si on a vendu ET acheté le produit)
            df_final['Marge_Unitaire_Moyenne'] = np.where(
                (df_final['Prix_Vente_Moyen'] > 0) & (df_final['CMUP_Achat'] > 0),
                df_final['Prix_Vente_Moyen'] - df_final['CMUP_Achat'],
                0
            )

        if 'Marge_Unitaire_Moyenne' in df_final.columns and 'Quantite_Totale_Vendue' in df_final.columns:
            df_final['Marge_Globale'] = df_final['Marge_Unitaire_Moyenne'] * df_final['Quantite_Totale_Vendue']

        if 'Marge_Globale' in df_final.columns and 'Total_Montant_HT_Vente' in df_final.columns:
            df_final['Pourcentage_Gain'] = np.where(
                df_final['Total_Montant_HT_Vente'] > 0,
                (df_final['Marge_Globale'] / df_final['Total_Montant_HT_Vente']) * 100,
                0
            )

        # Réorganiser les colonnes pour que ce soit beau dans Streamlit
        colonnes_ordonnees = ['Code Produit', 'Produit']
        if 'Categorie' in df_final.columns: colonnes_ordonnees.append('Categorie')
        
        # Ajout du reste des colonnes existantes
        reste_colonnes = [c for c in df_final.columns if c not in colonnes_ordonnees]
        df_final = df_final[colonnes_ordonnees + reste_colonnes]

        df_final.to_csv(output_fusion, index=False)
        print("✅ Fusion et KPIs générés avec succès.")
        return True
    except Exception as e:
        print(f"❌ Erreur Fusion : {e}")
        return False