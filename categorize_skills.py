import psycopg2

conn = psycopg2.connect(
    host="localhost",
    port=5432,
    dbname="job_intelligent_dw",
    user="airflow",
    password="airflow"
)
cursor = conn.cursor()

languages = ['Allemand', 'Anglais', 'Arabe', 'Chinois', 'Espagnol', 'Français', 'Portugais', 'Bilingue', 'Multilingue']
degrees = ['Bac', 'Bac+2', 'Bac+3', 'Bac+5', 'Baccalauréat', 'Cap', 'Deug', 'Doctorat', 'Dut', 'Licence', 'Master', 'Bts']
other = ['Achat', 'Audit', 'Autonomie', 'Btp', 'Commerce', 'Communication', 'Comptabilité', 'Comptable', 'Conduite', 'Contrôle De Gestion', 'Coordination', 'Créativité', 'Cuisine', 'Design', 'Électricité', 'Esprit D\'Équipe', 'Finance', 'Fiscalité', 'Formation Continue', 'Génie Civil', 'Gestion Administrative', 'Gestion De Projet', 'Hse', 'Leadership', 'Logistique', 'Maintenance', 'Management', 'Marketing', 'Négociation', 'Organisation', 'Paie', 'Permis B', 'Planification', 'Procurement', 'Production', 'Qualité', 'Recrutement', 'Restauration', 'Rh', 'Rigueur', 'Sage', 'Sécurité', 'Solidworks', 'Soudure', 'Stratégie', 'Supply Chain', 'Tournage', 'Travail D\'Équipe', 'Usinage', 'Vente', 'Réseaux Sociaux', 'Résolution De Problèmes', 'Ressources Humaines']

cursor.execute("UPDATE dim_skill SET skill_category = 'Language' WHERE skill_name = ANY(%s)", (languages,))
cursor.execute("UPDATE dim_skill SET skill_category = 'Degree' WHERE skill_name = ANY(%s)", (degrees,))
cursor.execute("UPDATE dim_skill SET skill_category = 'Other' WHERE skill_name = ANY(%s)", (other,))
cursor.execute("UPDATE dim_skill SET skill_category = 'IT/AI' WHERE skill_category IS NULL")

conn.commit()
cursor.close()
conn.close()
print("Skills categorized successfully.")
