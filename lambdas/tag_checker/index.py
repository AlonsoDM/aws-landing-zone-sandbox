import os
import boto3
from botocore.exceptions import ClientError

REQUIRED = ["Project", "Owner", "Environment"]
ec2 = boto3.client("ec2")
s3 = boto3.client("s3")
sns = boto3.client("sns")

def missing(tags):
    keys = {t["Key"] for t in (tags or [])}
    return [k for k in REQUIRED if k not in keys]

def handler(event, context):
    findings = []
    for page in ec2.get_paginator("describe_instances").paginate():
        for res in page["Reservations"]:
            for i in res["Instances"]:
                if i["State"]["Name"] == "terminated":
                    continue
                m = missing(i.get("Tags"))
                if m:
                    findings.append(f"EC2 {i['InstanceId']}: missing {', '.join(m)}")
    for page in ec2.get_paginator("describe_volumes").paginate():
        for v in page["Volumes"]:
            m = missing(v.get("Tags"))
            if m:
                findings.append(f"EBS {v['VolumeId']}: missing {', '.join(m)}")
    for b in s3.list_buckets()["Buckets"]:
        try:
            tags = s3.get_bucket_tagging(Bucket=b["Name"])["TagSet"]
        except ClientError:
            tags = []
        m = missing(tags)
        if m:
            findings.append(f"S3 {b['Name']}: missing {', '.join(m)}")
    if findings:
        sns.publish(
            TopicArn=os.environ["TOPIC_ARN"],
            Subject=f"[sandbox] {len(findings)} untagged resources",
            Message="\n".join(findings),
        )
    return {"untagged": len(findings), "findings": findings}
