import boto3

def lambda_handler(event):
    bucket_name = event["bucket"]
    key_name = event["key"]
    
    s3_client = boto3.client("s3")
    
    response = s3_client.get_object(Bucket=bucket_name, Key=key_name)
    content = response['Body'].read().decode('utf-8')
    
    print(f"Fichier {key_name} lu depuis {bucket_name}")
    return {"status": "success", "message": f"Fichier {key_name} lu depuis {bucket_name}"}

# Liste de tous les CSV
csv_files = [
    "validations-reseau-ferre-nombre-validations-par-jour-1er-trimestre.csv",
    "validations-reseau-surface-nombre-validations-par-jour-1er-trimestre.csv",
    "referentiel-des-lignes.csv",
    "offre-horaires-tc-gtfs-idfm.csv"
]

if __name__ == "__main__":
    for key in csv_files:
        lambda_handler({"bucket": "cf-raw-traffic", "key": key})
