import boto3
import csv
import io

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('MetroLines')

def lambda_handler(event, context):
    bucket = event['Records'][0]['s3']['bucket']['name']
    key = event['Records'][0]['s3']['object']['key']

    s3 = boto3.client('s3')
    obj = s3.get_object(Bucket=bucket, Key=key)
    csv_content = obj['Body'].read().decode('utf-8').splitlines()

    reader = csv.DictReader(csv_content)
    for row in reader:
        table.put_item(Item={
            'line_id': row['id'],
            'nom_ligne': row['nom'],
            'type_transport': row['mode'],
            'zone': row['zone'],
            'actif': row['statut']
        })

    return {'status': 'success'}
