import boto3
import csv
import io

# Initialisation DynamoDB
dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('TrafficData')

# Liste des fichiers CSV dans S3
csv_files = [
    "validations-reseau-ferre-nombre-validations-par-jour-1er-trimestre.csv",
    "validations-reseau-surface-nombre-validations-par-jour-1er-trimestre.csv",
    "referentiel-des-lignes.csv",
    "offre-horaires-tc-gtfs-idfm.csv"
]

s3 = boto3.client('s3')
bucket_name = "cf-raw-traffic"

def read_csv_from_s3(file_name):
    print(f"Lecture du fichier {file_name} depuis S3...")
    obj = s3.get_object(Bucket=bucket_name, Key=file_name)
    data = obj['Body'].read().decode('utf-8')
    reader = csv.DictReader(io.StringIO(data), delimiter=';')
    rows = list(reader)
    print(f"{len(rows)} lignes lues dans {file_name}")
    return rows

def remove_duplicates(rows):
    seen_keys = set()
    unique_rows = []
    for row in rows:
        # clé primaire DynamoDB : line_id + timestamp
        if 'ida' not in row or 'jour' not in row:
            continue  # ignorer les fichiers qui n'ont pas ces colonnes
        key = (row['ida'], row['jour'])
        if key not in seen_keys:
            seen_keys.add(key)
            unique_rows.append(row)
    return unique_rows

def batch_insert(rows):
    print(f"Insertion de {len(rows)} lignes dans DynamoDB...")
    with table.batch_writer() as batch:
        for row in rows:
            # Adapter l'item à la clé primaire de la table
            item = {
                'line_id': row['ida'],
                'timestamp': row['jour']
            }
            # Ajouter d'autres champs si présents
            for k in row:
                if k not in ['ida', 'jour']:
                    value = row[k]
                    # Convertir les nombres en int si possible
                    try:
                        value = int(value)
                    except:
                        pass
                    item[k] = value
            batch.put_item(Item=item)
    print("Insertion terminée.")

def main():
    for file_name in csv_files:
        rows = read_csv_from_s3(file_name)
        unique_rows = remove_duplicates(rows)
        if unique_rows:
            batch_insert(unique_rows)
        else:
            print(f"Aucune ligne unique à insérer pour {file_name}")

if __name__ == "__main__":
    main()
