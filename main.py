import subprocess
import os
from processing import process_vente, process_achat, merge_datasets

def main():
    print("🚀 DÉMARRAGE DU PIPELINE DE DONNÉES...")
    
    os.makedirs('data', exist_ok=True)
    raw_vente = 'data/raw_vente.csv'
    raw_achat = 'data/raw_achat.csv'
    
    clean_vente = 'data/clean_vente.csv'
    clean_achat = 'data/clean_achat.csv'
    fusion_data = 'data/fusion_data.csv'

    # Vérification : Faut-il faire le traitement ?
    fichiers_nettoyes_presents = os.path.exists(clean_vente) and os.path.exists(clean_achat) and os.path.exists(fusion_data)
    
    if fichiers_nettoyes_presents:
        print("✅ Les données nettoyées existent déjà. On passe au lancement de l'application.")
        subprocess.run(["streamlit", "run", "app.py"])
        return

    if not os.path.exists(raw_vente) or not os.path.exists(raw_achat):
        print(f"⚠️ ATTENTION : Veuillez placer vos fichiers bruts dans le dossier 'data/'.")
        print(f"Noms attendus : '{raw_vente}' et '{raw_achat}'.")
        return

    # Traitement
    v_ok = process_vente(raw_vente, clean_vente)
    a_ok = process_achat(raw_achat, clean_achat)

    if v_ok and a_ok:
        m_ok = merge_datasets(clean_vente, clean_achat, fusion_data)
        if m_ok:
            print("🌐 Lancement de l'application Streamlit...")
            subprocess.run(["streamlit", "run", "app.py"])
        else:
            print("⚠️ Échec de la fusion, Streamlit annulé.")
    else:
        print("⚠️ Échec du nettoyage, Streamlit annulé.")

if __name__ == "__main__":
    main()