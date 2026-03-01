# Outil d'Analyse BI & Reporting (Multi-Datasets)

Une application complète de Business Intelligence (BI) développée en Python et Streamlit.

Cet outil permet d'importer des données brutes d'achats et de ventes, de les nettoyer automatiquement, de les fusionner intelligemment (calcul du CMUP et des marges), et d'explorer les résultats à travers un tableau de bord interactif complet.

## 🚀 Fonctionnalités Principales
- Pipeline de Données Automatisé : Nettoyage des montants (conversion des textes "1 234,00" en floats), extraction des dates, et dédoublonnage automatique.
- Fusion Intelligente (CMUP) : Regroupement des données par "Code Produit". Calcul automatique du Coût Moyen Unitaire Pondéré (Achat) et du Prix de Vente Moyen.
- KPIs Métiers Précis : Affichage dynamique du Chiffre d'Affaires (CA), des Dépenses, de la Marge Nette Globale, du Pourcentage de Gain et du Stock Théorique Restant.
- Alertes Intelligentes : Détection automatique des anomalies (produits vendus mais non achetés) et du stock dormant (produits achetés mais jamais vendus).
- Filtres Dynamiques : Filtrage croisé multi-critères (période, montants, catégories) s'adaptant automatiquement au dataset sélectionné.
- Générateur de Graphiques Multi-Dimensions : Création interactive de graphiques (Barres, Courbes, Camemberts, Nuages de points) avec segmentation par couleur personnalisable via Plotly.

## 📂 Architecture du Projet
```text
Mon_Projet_BI/
│
├── main.py # L'orchestrateur : lance le traitement des données puis l'interface web
├── processing.py # Le moteur métier : nettoyage, dédoublonnage, CMUP et fusion
├── app.py # L'interface utilisateur : Tableau de bord Streamlit
├── requirements.txt # Liste des dépendances Python
├── README.md # Documentation du projet
│
└── data/ # Dossier des données (à créer si inexistant)
├── raw_vente.csv # Fichier source des ventes (à fournir)
├── raw_achat.csv # Fichier source des achats (à fournir)
├── clean_vente.csv # (Généré auto) Ventes nettoyées
├── clean_achat.csv # (Généré auto) Achats nettoyés
└── fusion_data.csv # (Généré auto) Catalogue unifié avec KPIs
```
## 🛠 Installation et Utilisation

Ce projet utilise un environnement virtuel (`venv`) pour isoler les dépendances.
1. Activation de l'environnement virtuel
Ouvrez votre terminal à la racine du projet et activez votre environnement virtuel :
Sur Windows :
```bash
venv\Scripts\activate
```
Sur macOS et Linux :
```bash
source venv/bin/activate
```
2. Installation des dépendances
Une fois l'environnement activé, installez les bibliothèques requises via le fichier `requirements.txt` :
```bash
pip install -r requirements.txt
```
3. Préparation des données
Placez vos fichiers bruts dans le dossier `data/` à la racine du projet.
Attention, les fichiers doivent être nommés exactement comme suit et contenir les colonnes minimales requises :
`raw_achat.csv`
Colonnes requises : `Code Produit`, `QTY`, `Montant HT`
`raw_vente.csv`
Colonnes requises : `Code Produit`, `Qté`, `Montant HT`
4. Lancement de l'application
Exécutez simplement l'orchestrateur principal :
```bash
python main.py
```
Le script se chargera automatiquement de :
- Vérifier si les données ont déjà été traitées.
- Exécuter le nettoyage et la fusion si nécessaire.
- Lancer le serveur local Streamlit et ouvrir le tableau de bord dans votre navigateur par défaut.
Développé avec Python, Streamlit et Plotly.
```