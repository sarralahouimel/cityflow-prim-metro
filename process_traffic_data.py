import boto3
import pandas as pd
from datetime import datetime

# -----------------------------
# CONFIGURATION
# -----------------------------
REGION = 'eu-west-3'
TABLE_BRONZE = 'TrafficData'
S3_SILVER_PATH = 'silver_traffic.parquet'
TABLE_GOLD_TOP_LINES = 'TrafficTopLines'

# -----------------------------
# CONNEXION AWS
# -----------------------------
dynamodb = boto3.resource('dynamodb', region_name=REGION)
table_bronze = dynamodb.Table(TABLE_BRONZE)

# -----------------------------
# ETAPE 1 : LECTURE DES DONNEES BRONZE
# -----------------------------
def read_bronze_data():
    print("Lecture des données depuis DynamoDB Bronze...")
    items = []
    response = table_bronze.scan()
    items.extend(response['Items'])

    while 'LastEvaluatedKey' in response:
        response = table_bronze.scan(ExclusiveStartKey=response['LastEvaluatedKey'])
        items.extend(response['Items'])
    
    df = pd.DataFrame(items)
    print(f"{len(df)} lignes lues depuis Bronze")
    return df

# -----------------------------
# ETAPE 2 : NETTOYAGE / SILVER
# -----------------------------
def create_silver(df):
    print("Création du Silver...")
    if df.empty:
        print("Aucune donnée à traiter pour Silver")
        return df

    # Conversion timestamp
    if 'timestamp' in df.columns:
        df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')

    # Conversion colonnes numériques
    numeric_cols = ['nb_vald', 'line_id']
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # Supprimer lignes avec NaN dans colonnes essentielles
    essential_cols = ['line_id', 'timestamp', 'nb_vald']
    df = df.dropna(subset=[c for c in essential_cols if c in df.columns])

    # Supprimer doublons
    df = df.drop_duplicates(subset=['line_id', 'timestamp'])

    # Conversion int pour Dynamo/Parquet
    for col in ['nb_vald', 'line_id']:
        if col in df.columns:
            df[col] = df[col].astype(int)

    # Sauvegarde Silver
    df.to_parquet(S3_SILVER_PATH, index=False)
    print(f"{len(df)} lignes dans Silver sauvegardées dans {S3_SILVER_PATH}")
    return df

# -----------------------------
# ETAPE 3 : GOLD DATAMARTS
# -----------------------------
def create_gold_datamarts(df):
    print("Création des Gold datamarts...")
    if df.empty:
        print("Aucune donnée pour Gold")
        return
    
    # Top 10 lignes les plus actives
    if 'line_id' in df.columns:
        top_lines = df.groupby('line_id').size().sort_values(ascending=False).head(10).reset_index()
        top_lines.columns = ['line_id', 'count']
        print("Top 10 lignes les plus actives :")
        print(top_lines)

        # Insertion dans DynamoDB Gold
        table_gold = dynamodb.Table(TABLE_GOLD_TOP_LINES)
        for _, row in top_lines.iterrows():
            table_gold.put_item(Item={
                'line_id': str(row['line_id']),
                'count': int(row['count'])
            })
        print("Gold datamart inséré dans DynamoDB")

# -----------------------------
# MAIN
# -----------------------------
def main():
    df_bronze = read_bronze_data()
    df_silver = create_silver(df_bronze)
    create_gold_datamarts(df_silver)

if __name__ == "__main__":
    main()
