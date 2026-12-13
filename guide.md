# Guide: AWS Cloud Engineer sandbox in one weekend

Dec 12, 2026 · @Alonso

## Summary and the plan to keep costs low

You will build everything the recruiter asked for across two AWS accounts, in one region, **us-east-2 (Ohio)**:

| Phase | Account | What you build | Expected cost |
| --- | --- | --- | --- |
| 1 (Saturday, Sunday morning) | **Account A**: your new account, made with AWS's new sign-up, Free plan with credits, region us-east-2 | Budgets, modular CloudFormation, EC2, drift detection, tag-checking Lambda, GitHub Actions with OIDC | $0 (credits pay; the Free plan cannot charge you) |
| 2 (Sunday) | **Account B**: a new account made with the classic sign-up, paid plan, Organizations management account | Control Tower landing zone, 2 OUs, 2 Account Factory accounts, Identity Center, 2 SCPs, StackSet to an OU, Tag Policy, Service Catalog | About $1–3 for the weekend; \~$1–4/month if you keep it |

Why two accounts:

- Account A was created with **Sign up for AWS (new)**. That kind of account does not support AWS Organizations, Control Tower, IAM Identity Center or Service Catalog ([AWS docs](https://docs.aws.amazon.com/accounts/latest/reference/supported-services-sign-up-new.html)). Turning on its "advanced features" to get them is irreversible, so you leave it as it is.
- Joining an organization or enabling Control Tower ends Free Tier credits immediately ([AWS Free Tier FAQs](https://aws.amazon.com/free/faqs/)). Keeping account A out of it protects your credits.

What phase 2 costs, because account B has no credits:

| Item | Cost | How you keep it low |
| --- | --- | --- |
| Control Tower itself | $0 | It has no fee of its own ([pricing](https://aws.amazon.com/controltower/pricing/)) |
| AWS Config, turned on by Control Tower | About $1–4 per month while the landing zone exists | One governed region, no detective controls, few resources |
| CloudTrail organization trail, log bucket, Service Catalog product, SNS | Cents | No extra trails, tiny usage |
| Organizations, Identity Center, SCPs, Tag Policies, StackSets | $0 | No charge of their own |
| EC2, NAT, anything with an hourly price | Not used in account B | All compute lives in account A |

Ground rules for the whole weekend:

- Always work in **us-east-2**. Account A is locked to it; in account B you choose it.
- Never create a NAT Gateway, a Load Balancer, RDS or EKS. Those burn credits fast (account A) or cost real money (account B).
- In Control Tower, never enable **detective controls** (each is a billed AWS Config rule), **AWS Backup** or **KMS encryption** of the landing zone ($1 per key per month).
- Every resource gets the tags `Project=aws-sandbox`, `Owner=<your-name>`, `Environment=dev`.
- Delete the EC2 stack when you are not using it.
- No long-lived access keys: avoid them on your laptop, and never put them in GitHub.

## Before you start (Friday night, 30 min)

- [x] **Account A** exists: your new account with credits, region us-east-2.
- [ ] Five email addresses for account B and its member accounts, each used only once in AWS. Gmail aliases work: `yourname+mgmt@gmail.com` (account B itself), `yourname+log@gmail.com`, `yourname+audit@gmail.com`, `yourname+dev@gmail.com`, `yourname+prod@gmail.com`.
- [ ] A debit or credit card for account B.
- [x] A GitHub account and an empty public repo: `AlonsoDM/aws-landing-zone-sandbox`.
- [x] Install [Git](https://git-scm.com/downloads), an editor (this guide assumes [Zed](https://zed.dev/), which has built-in YAML and Python support; there is no AWS Toolkit for it, so you use CloudShell and the AWS CLI instead), and the [AWS CLI v2](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html).
- [x] Install Python 3.12 or newer, then `pip install cfn-lint` (it checks your templates before you deploy).
- [ ] An MFA app on your phone (Google Authenticator, Authy or Microsoft Authenticator).

If a term in this guide is new to you, look it up in the glossary below before you continue.

## Glossary

Every term this guide uses, in plain words, grouped by topic. Come back here whenever a step mentions something you don't recognize.

### Billing and cost

| Term | What it means |
| --- | --- |
| Free Tier credits | Up to $200 that AWS gives a brand-new customer to spend on most services. They expire after 6 months, or as soon as the account joins Organizations or enables Control Tower. |
| Free plan / Paid plan | The two account plans. On the Free plan AWS cannot charge you; on the Paid plan you pay what credits don't cover. Account A is on the Free plan, account B on the Paid plan. |
| Always-free offers | Monthly allowances every account gets, e.g. 1 million Lambda requests and 1 million SNS publishes. |
| Consolidated billing | In an organization, the management account pays for every member account on one bill. |
| AWS Budgets | A service that emails you when spending reaches an amount you set. Your smoke alarm for costs. |
| Zero spend budget | A ready-made budget that alerts you the moment any real (non-credit) charge appears. |
| Cost Explorer | Charts that show what you spent, per service, per account and per day. |

### Accounts, identity and access

| Term | What it means |
| --- | --- |
| AWS account | A container for resources and bills, identified by a 12-digit ID. Think of it as an apartment: separate walls, separate bill. |
| Sign up for AWS (new) / (advanced) | AWS's two sign-ups. *New* creates a simplified "project" account with one assigned region and fewer services (account A). *Advanced* is the classic sign-up with every service and a region selector (account B). |
| AWS Builder ID | The login account A uses (via Google, GitHub, Apple or Amazon). |
| Root user | The email a classic account was created with. It can do anything, including close the account, so you lock it with MFA and stop using it. |
| IAM (Identity and Access Management) | The service that decides who can do what in an account. |
| IAM user | A login inside one account. In account B you use one admin user until Identity Center is ready. In account A, IAM users can't sign in to the console, so you don't create any. |
| IAM role | A set of permissions that someone or something *assumes* temporarily (an EC2 instance, a Lambda, GitHub Actions). No password, no permanent keys. |
| IAM policy | A JSON document that allows or denies actions, for example "allow `s3:ListBucket`". AWS ships ready-made ones like `AdministratorAccess`, `PowerUserAccess` (everything except managing IAM) and `ReadOnlyAccess`. |
| Trust policy | The part of a role that says *who* may assume it, for example "only GitHub, only from the `main` branch of this repo". |
| Least privilege | Give each person or tool only the permissions it needs, nothing more. Interviewers love this phrase. |
| MFA | Multi-factor authentication: a 6-digit code from your phone in addition to the password. |
| Access key | A permanent ID + secret pair for the CLI or code. Dangerous if leaked, which is why this guide avoids them. |
| STS / temporary credentials | AWS Security Token Service issues credentials that expire after minutes or hours. Roles, OIDC and Identity Center all use them. |
| ARN | Amazon Resource Name, the unique "address" of any resource, e.g. `arn:aws:iam::123456789012:role/github-actions-deploy`. |
| Region | A geographic location with its own data centers, e.g. `us-east-2` (Ohio). Most resources live in one region. |
| AWS CLI | The `aws ...` command-line tool. |
| CloudShell | A terminal inside the AWS console, already logged in as you, in whichever account you are signed in to. No keys needed. |

### Multi-account governance

| Term | What it means |
| --- | --- |
| AWS Organizations | A free service that groups many AWS accounts under one company, with one bill and central rules. Control Tower is built on top of it. |
| Management account | The account that creates the organization and controls it (account B). SCPs never restrict it. |
| Member account | Any other account in the organization (`Log Archive`, `Audit`, `sandbox-dev`, `sandbox-prod`). |
| OU (Organizational Unit) | A folder of accounts inside the organization, e.g. `Workloads` or `Security`. Rules attached to an OU apply to every account in it. |
| Control Tower | An AWS service that builds a best-practice multi-account setup for you (a "landing zone") on top of Organizations: OUs, shared accounts, logging, guardrails and Identity Center. Free itself; you pay for the AWS Config and logging it turns on. |
| Landing zone | A ready-to-use, governed multi-account environment. What Control Tower creates. |
| Log Archive account | A Control Tower account that stores CloudTrail and Config logs from every account, where nobody can easily delete them. |
| Audit account | A Control Tower account that security teams use to look into every other account. |
| Account Factory | The Control Tower feature that creates new accounts from a standard recipe, already enrolled in the OU and its guardrails. |
| Controls (guardrails) | Control Tower rules. *Preventive* ones are SCPs (free), *detective* ones are AWS Config rules (billed), *proactive* ones check CloudFormation before it deploys. |
| SCP (Service Control Policy) | A guardrail attached to an OU or account that sets the *maximum* anything there can do. It never grants permissions; it only blocks. Example: "nobody may use regions other than us-east-2". |
| Tag Policy | An organization rule that standardizes tag values, e.g. `Environment` may only be `dev` or `prod`. It does not force the tag to exist. |
| IAM Policy Simulator | A web tool that tells you whether a policy would allow or deny an action, so you can test before you apply. |
| IAM Identity Center (formerly AWS SSO) | Single sign-on for the whole organization: one user and one login page give access to several accounts. Control Tower sets it up. |
| Permission set | In Identity Center, a reusable bundle of permissions (e.g. `AWSAdministratorAccess`, `AWSReadOnlyAccess`) that you assign to a user for a specific account. |
| AWS access portal | The Identity Center login page that lists the accounts you may enter. |
| StackSet | A CloudFormation feature that deploys the same template to many accounts (and regions) at once, including accounts added to an OU later. |
| AWSControlTowerExecution | The admin role Control Tower creates in every account it manages. Your SCPs exempt it so Control Tower keeps working. |
| Landing zone drift | When someone changes Control Tower's setup outside Control Tower (e.g. moves an account between OUs by hand). Control Tower reports it and offers a repair. |

### Infrastructure as code (IaC)

| Term | What it means |
| --- | --- |
| Infrastructure as code | Describing servers, networks and permissions in text files that live in Git, instead of clicking in the console. Repeatable and reviewable. |
| CloudFormation | AWS's IaC service. You write a YAML template; AWS creates, updates or deletes the resources to match it. |
| Template | The YAML file that describes the resources. |
| Stack | One deployed copy of a template. Deleting the stack deletes everything it created. |
| Parameters / Outputs | Inputs a template accepts (e.g. an email) and values it returns after deploying (e.g. the website URL). |
| Export / ImportValue | How one stack shares an output with another, which is what makes templates "modular". |
| Capabilities (`CAPABILITY_IAM`) | A flag you add to say "yes, I know this template creates IAM roles". |
| Drift / drift detection | Drift is when someone changes a resource by hand so it no longer matches its template. Drift detection compares the two and shows the difference. |
| cfn-lint | A tool that checks templates for errors before you deploy. |

### Compute, storage, network and services

| Term | What it means |
| --- | --- |
| EC2 | Elastic Compute Cloud: virtual machines ("instances") you rent by the hour. |
| Instance type | The size of the VM. This guide uses `t4g.micro` (2 vCPU, 1 GB RAM, ARM/Graviton), which the Free plan covers with credits. |
| AMI | Amazon Machine Image: the operating-system image an instance boots from (here Amazon Linux 2023 for ARM). |
| UserData | A script an instance runs on its first boot (here it installs nginx). |
| EBS | Elastic Block Store: the virtual hard disk attached to an EC2 instance. |
| VPC | Virtual Private Cloud: your private network in AWS. Your template creates a small one, so you don't depend on a default VPC. |
| Subnet | A slice of a VPC in one availability zone. A *public* subnet has a route to the internet. |
| Internet Gateway | Connects a VPC to the internet. Free (unlike a NAT Gateway). |
| Security Group | A virtual firewall around an instance. Yours allows only port 80 (HTTP) in. |
| Public IPv4 address | The internet address of your instance. AWS charges $0.005 per hour for it (paid by credits in account A). |
| NAT Gateway | Lets private servers reach the internet. Expensive (\~$30+/month); never create one here. |
| SSM Session Manager | Opens a terminal on an instance through the AWS console, with no SSH, no open port 22 and no key files. |
| Instance profile | The wrapper that attaches an IAM role to an EC2 instance. |
| nginx | A popular web server; it serves the test page on your instance. |
| Lambda | Runs a function (here Python) without you managing a server. This one stays inside the always-free allowance. |
| EventBridge | Triggers things on events or schedules, like a cron job. Here it runs the Lambda once a day. |
| SNS | Simple Notification Service: sends messages to subscribers, here an email to you. |
| S3 / bucket | Simple Storage Service: file storage. A bucket is a named container of files. |
| Tags | Key=value labels on resources (`Owner=ana`). Used for cost reports, ownership and automation. |
| CloudTrail | The audit log of every API call: who did what, when, from where. Every account has 90 days of free *Event history*; Control Tower adds an *organization trail* in account B. |
| AWS Config | Records resource configurations over time and checks rules. Control Tower turns it on; it bills per configuration change recorded. |
| Service Catalog | A store of pre-approved templates that people can launch with a click without broad permissions. Account Factory itself is built on it. Not available in account A. |
| Portfolio / Product | In Service Catalog, a product is one approved template (your S3 bucket); a portfolio is a group of products shared with users. |
| TagOptions | Service Catalog tags that are applied automatically to everything launched from a portfolio. |

### CI/CD and source control

| Term | What it means |
| --- | --- |
| Git / repo | Git tracks versions of your files; a repo (repository) is one project's folder of tracked files. |
| CI/CD | Continuous integration / continuous delivery: every push is checked and deployed automatically. |
| GitHub Actions | GitHub's CI/CD service. A **workflow** (YAML in `.github/workflows/`) contains **jobs**, which contain **steps**. |
| Pull request (PR) | A proposed change that is reviewed and checked before it merges into `main`. |
| OIDC (OpenID Connect) | A standard for proving identity with signed tokens. GitHub proves "this run comes from repo X, branch main" and AWS hands back temporary credentials, so no keys are stored. |
| AssumeRoleWithWebIdentity | The STS call that swaps GitHub's OIDC token for temporary AWS credentials. You will see it in CloudTrail. |
| Mermaid | A text format for diagrams that GitHub renders automatically in Markdown files. |

# Phase 1 · Account A (credits, us-east-2)

## Saturday 9:00–10:30 · Secure account A and set up Budgets

By the end of this block account A is locked down and emails you before you spend a single dollar of real money.

### 1. Secure your sign-in

Account A signs in with an **AWS Builder ID** (Google, GitHub, Apple or Amazon), not a root email and password.

1. Turn on MFA on whatever you signed in with (your Google, GitHub, Apple or Amazon account). Whoever has that login has your AWS account.
2. Don't create IAM users or access keys: in this kind of account IAM users can't use the console anyway, and you won't need them.

### 2. Budgets: alerts from day one

Create two budgets in **Billing and Cost Management → Budgets → Create budget**:

1. **Zero spend budget** (template): alerts you as soon as any real charge appears.
2. **Monthly cost budget** of **$5** with alerts at 50%, 80% and 100% to your email. In the advanced options, untick the option that subtracts credits, so you see what you are *using*, not only what you pay.

Also open **Billing and Cost Management → Free Tier** (or **Credits**) and note your credit balance and expiry date. Screenshot the budgets and the credits: they go in the README.

On the Free plan AWS cannot charge your card. When the credits or the 6 months run out, AWS asks you to upgrade; if you don't, the account closes. Nothing bills you by surprise.

### 3. A terminal with no access keys

Open **CloudShell** (the `>_` icon at the top of the console): a terminal with the AWS CLI already signed in. Test it:

```bash
aws sts get-caller-identity
echo $AWS_REGION
```

The second command should print `us-east-2`. (CloudShell sets the region in this environment variable, so `aws configure get region` prints nothing there.) If both work, account A is ready.

## Saturday 10:30–14:00 · Repo and EC2 with modular CloudFormation

By the end you have a web server on EC2 built 100% from code, with no SSH port open, and a professionally structured repo.

### 1. Repo structure

"Modular" means one template per responsibility, connected with `Outputs`/`Export` and `ImportValue`. Create this in your `aws-landing-zone-sandbox` repo:

```text
aws-landing-zone-sandbox/
├── README.md
├── docs/
│   └── architecture.md          # diagram (Mermaid)
├── lambdas/
│   └── tag_checker/
│       └── index.py             # code of the tag checker Lambda
├── templates/
│   ├── 00-github-oidc.yaml      # role for GitHub Actions (deployed by hand once)  - account A
│   ├── 10-base.yaml             # alerts SNS topic + artifacts bucket              - account A and sandbox-dev
│   ├── 15-network.yaml          # small VPC, one public subnet, no NAT             - account A
│   ├── 20-web-ec2.yaml          # web server                                       - account A
│   ├── 30-tag-checker.yaml      # Lambda that finds untagged resources             - account A
│   ├── 40-service-catalog.yaml  # portfolio + product                              - sandbox-dev
│   └── products/
│       └── s3-bucket-tagged.yaml
├── policies/                    # SCPs and Tag Policy                              - account B
├── stacksets/
│   └── baseline-role.yaml       # deployed to an OU                                - account B
└── .github/workflows/
    └── deploy.yml
```

### 2. Base template: `templates/10-base.yaml`

```yaml
AWSTemplateFormatVersion: '2010-09-09'
Description: Sandbox base - alerts SNS topic and artifacts bucket
Parameters:
  AlertEmail:
    Type: String
    Description: Email address that receives alerts
Resources:
  AlertsTopic:
    Type: AWS::SNS::Topic
    Properties:
      TopicName: sandbox-alerts
      Subscription:
        - Protocol: email
          Endpoint: !Ref AlertEmail
  ArtifactsBucket:
    Type: AWS::S3::Bucket
    Properties:
      BucketName: !Sub sandbox-artifacts-${AWS::AccountId}
      PublicAccessBlockConfiguration:
        BlockPublicAcls: true
        BlockPublicPolicy: true
        IgnorePublicAcls: true
        RestrictPublicBuckets: true
Outputs:
  AlertsTopicArn:
    Value: !Ref AlertsTopic
    Export:
      Name: sandbox-AlertsTopicArn
  ArtifactsBucketName:
    Value: !Ref ArtifactsBucket
    Export:
      Name: sandbox-ArtifactsBucket
```

### 3. Network template: `templates/15-network.yaml`

A VPC with one public subnet and an Internet Gateway. All of it is free; there is deliberately no NAT Gateway.

```yaml
AWSTemplateFormatVersion: '2010-09-09'
Description: Sandbox network - one VPC, one public subnet, no NAT
Resources:
  Vpc:
    Type: AWS::EC2::VPC
    Properties:
      CidrBlock: 10.20.0.0/16
      EnableDnsSupport: true
      EnableDnsHostnames: true
      Tags:
        - Key: Name
          Value: sandbox-vpc
  InternetGateway:
    Type: AWS::EC2::InternetGateway
  GatewayAttachment:
    Type: AWS::EC2::VPCGatewayAttachment
    Properties:
      VpcId: !Ref Vpc
      InternetGatewayId: !Ref InternetGateway
  PublicSubnet:
    Type: AWS::EC2::Subnet
    Properties:
      VpcId: !Ref Vpc
      CidrBlock: 10.20.1.0/24
      AvailabilityZone: !Select [0, !GetAZs '']
      MapPublicIpOnLaunch: true
  PublicRouteTable:
    Type: AWS::EC2::RouteTable
    Properties:
      VpcId: !Ref Vpc
  DefaultRoute:
    Type: AWS::EC2::Route
    DependsOn: GatewayAttachment
    Properties:
      RouteTableId: !Ref PublicRouteTable
      DestinationCidrBlock: 0.0.0.0/0
      GatewayId: !Ref InternetGateway
  PublicSubnetRoutes:
    Type: AWS::EC2::SubnetRouteTableAssociation
    Properties:
      SubnetId: !Ref PublicSubnet
      RouteTableId: !Ref PublicRouteTable
Outputs:
  VpcId:
    Value: !Ref Vpc
    Export:
      Name: sandbox-VpcId
  PublicSubnetId:
    Value: !Ref PublicSubnet
    Export:
      Name: sandbox-PublicSubnetId
```

### 4. EC2 template: `templates/20-web-ec2.yaml`

Amazon Linux 2023 (ARM) with nginx on a `t4g.micro`. Port 22 stays closed: you get in with **SSM Session Manager**, which is exactly what an interviewer wants to hear.

```yaml
AWSTemplateFormatVersion: '2010-09-09'
Description: EC2 web server (AL2023 + nginx), access through SSM, no SSH
Parameters:
  InstanceType:
    Type: String
    Default: t4g.micro
  LatestAmiId:
    Type: AWS::SSM::Parameter::Value<AWS::EC2::Image::Id>
    Default: /aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-arm64
Resources:
  WebSecurityGroup:
    Type: AWS::EC2::SecurityGroup
    Properties:
      GroupDescription: HTTP in only, no SSH
      VpcId: !ImportValue sandbox-VpcId
      SecurityGroupIngress:
        - IpProtocol: tcp
          FromPort: 80
          ToPort: 80
          CidrIp: 0.0.0.0/0
  InstanceRole:
    Type: AWS::IAM::Role
    Properties:
      AssumeRolePolicyDocument:
        Version: '2012-10-17'
        Statement:
          - Effect: Allow
            Principal:
              Service: ec2.amazonaws.com
            Action: sts:AssumeRole
      ManagedPolicyArns:
        - arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore
  InstanceProfile:
    Type: AWS::IAM::InstanceProfile
    Properties:
      Roles:
        - !Ref InstanceRole
  WebServer:
    Type: AWS::EC2::Instance
    Properties:
      ImageId: !Ref LatestAmiId
      InstanceType: !Ref InstanceType
      SubnetId: !ImportValue sandbox-PublicSubnetId
      SecurityGroupIds:
        - !Ref WebSecurityGroup
      IamInstanceProfile: !Ref InstanceProfile
      BlockDeviceMappings:
        - DeviceName: /dev/xvda
          Ebs:
            VolumeSize: 8
            VolumeType: gp3
            Encrypted: true
      UserData:
        Fn::Base64: |
          #!/bin/bash
          dnf install -y nginx
          echo '<h1>AWS Sandbox: deployed with CloudFormation</h1>' > /usr/share/nginx/html/index.html
          systemctl enable --now nginx
      Tags:
        - Key: Name
          Value: sandbox-web
Outputs:
  WebUrl:
    Value: !Sub http://${WebServer.PublicDnsName}
  InstanceId:
    Value: !Ref WebServer
```

### 5. Deploy by hand the first time (from CloudShell)

Push the files to GitHub, open CloudShell in account A and run:

```bash
git clone https://github.com/AlonsoDM/aws-landing-zone-sandbox.git && cd aws-landing-zone-sandbox
pip install cfn-lint && cfn-lint templates/*.yaml

TAGS="Project=aws-sandbox Owner=<your-name> Environment=dev"

aws cloudformation deploy --stack-name sandbox-base \
  --template-file templates/10-base.yaml \
  --parameter-overrides AlertEmail=<your-email> --tags $TAGS

aws cloudformation deploy --stack-name sandbox-network \
  --template-file templates/15-network.yaml --tags $TAGS

aws cloudformation deploy --stack-name sandbox-web \
  --template-file templates/20-web-ec2.yaml \
  --capabilities CAPABILITY_IAM --tags $TAGS
```

`--tags` on the stack makes CloudFormation put the three tags on every resource it creates. Confirm the SNS subscription email you receive.

If the web stack fails with "instance type is not supported in your requested Availability Zone", change `!Select [0, ...]` to `!Select [1, ...]` in the network template and redeploy both stacks.

### 6. Check it

1. CloudFormation → `sandbox-web` → Outputs → open `WebUrl` in your browser.
2. EC2 → the instance → **Connect** → **Session Manager** → Connect. You are inside with no SSH and no keys.
3. Screenshot both for the README.

Cost: the instance and its public IP come out of your credits (about $0.32 per day). When you stop for the day, delete it with `aws cloudformation delete-stack --stack-name sandbox-web`; one command or one `git push` brings it back.

## Saturday 15:00–19:00 · Drift detection and the tag Lambda

By the end you can detect manual changes and you have an automatic tag audit.

### 1. Drift detection (30 min)

Drift = the real infrastructure no longer matches the template because someone changed it by hand.

1. Console → EC2 → Security Groups → the one from the `sandbox-web` stack → Edit inbound rules → add TCP 8080 from `0.0.0.0/0`. This is your "manual" change.
2. In CloudShell:

```bash
ID=$(aws cloudformation detect-stack-drift --stack-name sandbox-web \
  --query StackDriftDetectionId --output text)
sleep 20
aws cloudformation describe-stack-drift-detection-status --stack-drift-detection-id $ID
aws cloudformation describe-stack-resource-drifts --stack-name sandbox-web \
  --stack-resource-drift-status-filters MODIFIED
```

3. You will see `WebSecurityGroup` as `MODIFIED`, with the exact difference. Screenshot it in the console (Stack actions → View drift results).
4. Fix it by deleting the 8080 rule by hand, then run detection again until you see `IN_SYNC`.

### 2. A Lambda that reports untagged resources (1 h 30)

A Python Lambda runs once a day, checks EC2 instances, EBS volumes and S3 buckets, and emails you through SNS a list of those missing `Project`, `Owner` or `Environment`.

The code lives in its own file, `lambdas/tag_checker/index.py`:

```python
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
```

`templates/30-tag-checker.yaml` points to that folder:

```yaml
AWSTemplateFormatVersion: '2010-09-09'
Description: Daily Lambda that reports resources missing required tags
Metadata:
  cfn-lint:
    config:
      ignore_checks:
        - W3002  # Code is a local folder, uploaded by 'aws cloudformation package'
Resources:
  TagCheckerRole:
    Type: AWS::IAM::Role
    Properties:
      AssumeRolePolicyDocument:
        Version: '2012-10-17'
        Statement:
          - Effect: Allow
            Principal:
              Service: lambda.amazonaws.com
            Action: sts:AssumeRole
      ManagedPolicyArns:
        - arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
      Policies:
        - PolicyName: read-tags-and-notify
          PolicyDocument:
            Version: '2012-10-17'
            Statement:
              - Effect: Allow
                Action:
                  - ec2:DescribeInstances
                  - ec2:DescribeVolumes
                  - s3:ListAllMyBuckets
                  - s3:GetBucketTagging
                Resource: '*'
              - Effect: Allow
                Action: sns:Publish
                Resource: !ImportValue sandbox-AlertsTopicArn
  TagCheckerFunction:
    Type: AWS::Lambda::Function
    Properties:
      FunctionName: sandbox-tag-checker
      Runtime: python3.12
      Handler: index.handler
      Timeout: 60
      Role: !GetAtt TagCheckerRole.Arn
      Environment:
        Variables:
          TOPIC_ARN: !ImportValue sandbox-AlertsTopicArn
      Code: ../lambdas/tag_checker
  DailySchedule:
    Type: AWS::Events::Rule
    Properties:
      ScheduleExpression: rate(1 day)
      Targets:
        - Arn: !GetAtt TagCheckerFunction.Arn
          Id: tag-checker
  AllowEventBridge:
    Type: AWS::Lambda::Permission
    Properties:
      FunctionName: !Ref TagCheckerFunction
      Action: lambda:InvokeFunction
      Principal: events.amazonaws.com
      SourceArn: !GetAtt DailySchedule.Arn
```

`aws cloudformation package` zips the folder, uploads it to the artifacts bucket from `sandbox-base` and writes a copy of the template that points to the upload. Deploy that copy.

Deploy it and test it without waiting a day (the `sandbox-web` stack should exist, so there is something to check):

```bash
BUCKET=sandbox-artifacts-$(aws sts get-caller-identity --query Account --output text)

aws cloudformation package --template-file templates/30-tag-checker.yaml \
  --s3-bucket $BUCKET --output-template-file /tmp/30-tag-checker.yaml

aws cloudformation deploy --stack-name sandbox-tag-checker \
  --template-file /tmp/30-tag-checker.yaml \
  --capabilities CAPABILITY_IAM --tags $TAGS

aws lambda invoke --function-name sandbox-tag-checker out.json && cat out.json
```

It will most likely find a real problem, which makes a good interview story: your EC2 instance's **EBS volume**. Stack tags land on the instance but don't always reach its disk. To fix it, add `PropagateTagsToVolumeOnCreation: true` to `WebServer`, redeploy and invoke the Lambda again. To see an S3 finding too, create an untagged bucket by hand, invoke the Lambda, then delete the bucket.

At the end of Saturday, delete the `sandbox-web` stack, then `git commit` and `git push` everything.

## Sunday 9:00–12:00 · GitHub Actions with OIDC (no access keys)

Tip: do phase 2, steps 1 and 2 (create account B and launch the Control Tower setup) first thing this morning. Control Tower takes up to an hour to build, and you can do this block while it runs.

By the end, every `git push` to `main` lints your templates and deploys phase 1 to account A, and GitHub stores no keys at all: it requests temporary credentials through OIDC.

### 1. The role GitHub will assume: `templates/00-github-oidc.yaml`

Only the `main` branch of your repo can use this role. It gets `PowerUserAccess` plus IAM permissions limited to roles whose names start with `sandbox-` (the ones your stacks create), so it cannot grant itself more power.

```yaml
AWSTemplateFormatVersion: '2010-09-09'
Description: GitHub OIDC provider and deployment role
Parameters:
  GitHubRepo:
    Type: String
    Description: user/repo, for example AlonsoDM/aws-landing-zone-sandbox
Resources:
  GitHubOidcProvider:
    Type: AWS::IAM::OIDCProvider
    Properties:
      Url: https://token.actions.githubusercontent.com
      ClientIdList:
        - sts.amazonaws.com
      ThumbprintList:
        - 6938fd4d98bab03faadb97b34396831e3780aea1
  DeployRole:
    Type: AWS::IAM::Role
    Properties:
      RoleName: github-actions-deploy
      AssumeRolePolicyDocument:
        Version: '2012-10-17'
        Statement:
          - Effect: Allow
            Principal:
              Federated: !GetAtt GitHubOidcProvider.Arn
            Action: sts:AssumeRoleWithWebIdentity
            Condition:
              StringEquals:
                token.actions.githubusercontent.com:aud: sts.amazonaws.com
                token.actions.githubusercontent.com:sub: !Sub repo:${GitHubRepo}:ref:refs/heads/main
      ManagedPolicyArns:
        - arn:aws:iam::aws:policy/PowerUserAccess
      Policies:
        - PolicyName: manage-sandbox-roles
          PolicyDocument:
            Version: '2012-10-17'
            Statement:
              - Effect: Allow
                Action:
                  - iam:CreateRole
                  - iam:DeleteRole
                  - iam:GetRole
                  - iam:PassRole
                  - iam:TagRole
                  - iam:UntagRole
                  - iam:AttachRolePolicy
                  - iam:DetachRolePolicy
                  - iam:PutRolePolicy
                  - iam:DeleteRolePolicy
                  - iam:GetRolePolicy
                  - iam:ListRolePolicies
                  - iam:ListAttachedRolePolicies
                  - iam:ListInstanceProfilesForRole
                  - iam:CreateInstanceProfile
                  - iam:DeleteInstanceProfile
                  - iam:GetInstanceProfile
                  - iam:AddRoleToInstanceProfile
                  - iam:RemoveRoleFromInstanceProfile
                Resource:
                  - !Sub arn:aws:iam::${AWS::AccountId}:role/sandbox-*
                  - !Sub arn:aws:iam::${AWS::AccountId}:instance-profile/sandbox-*
Outputs:
  DeployRoleArn:
    Value: !GetAtt DeployRole.Arn
```

AWS no longer validates the thumbprint for GitHub, but it is kept for compatibility. Deploy this stack **by hand, once**, from CloudShell in account A (it is the chicken-and-egg step):

```bash
aws cloudformation deploy --stack-name sandbox-github-oidc \
  --template-file templates/00-github-oidc.yaml \
  --parameter-overrides GitHubRepo=AlonsoDM/aws-landing-zone-sandbox \
  --capabilities CAPABILITY_NAMED_IAM --tags $TAGS

aws cloudformation describe-stacks --stack-name sandbox-github-oidc \
  --query 'Stacks[0].Outputs[0].OutputValue' --output text
```

IAM roles are supported in account A. If this stack is refused because of the account type, keep the error message: it is a good README note, and you can deploy the same template to `sandbox-dev` in account B instead and point the workflow there.

### 2. Variables in GitHub

Repo → **Settings → Secrets and variables → Actions → Variables**, then create:

| Variable | Value |
| --- | --- |
| `AWS_DEPLOY_ROLE_ARN` | The ARN the previous command printed |
| `ALERT_EMAIL` | Your email |
| `OWNER` | Your name |

None of these is a secret. That is the point of OIDC: there is nothing to steal.

### 3. The workflow: `.github/workflows/deploy.yml`

```yaml
name: deploy
on:
  push:
    branches: [main]
  pull_request:

permissions:
  id-token: write   # required to request the OIDC token
  contents: read

env:
  AWS_REGION: us-east-2

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: pip install cfn-lint
      - run: cfn-lint templates/*.yaml templates/products/*.yaml

  deploy:
    needs: lint
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    env:
      TAGS: Project=aws-sandbox Owner=${{ vars.OWNER }} Environment=dev
    steps:
      - uses: actions/checkout@v5

      - uses: aws-actions/configure-aws-credentials@v6
        with:
          role-to-assume: ${{ vars.AWS_DEPLOY_ROLE_ARN }}
          aws-region: ${{ env.AWS_REGION }}

      - name: Base
        run: |
          aws cloudformation deploy --stack-name sandbox-base \
            --template-file templates/10-base.yaml \
            --parameter-overrides AlertEmail=${{ vars.ALERT_EMAIL }} \
            --tags $TAGS --no-fail-on-empty-changeset

      - name: Network
        run: |
          aws cloudformation deploy --stack-name sandbox-network \
            --template-file templates/15-network.yaml \
            --tags $TAGS --no-fail-on-empty-changeset

      - name: Web EC2
        run: |
          aws cloudformation deploy --stack-name sandbox-web \
            --template-file templates/20-web-ec2.yaml \
            --capabilities CAPABILITY_IAM --tags $TAGS --no-fail-on-empty-changeset

      - name: Tag checker
        run: |
          BUCKET=sandbox-artifacts-$(aws sts get-caller-identity --query Account --output text)
          aws cloudformation package --template-file templates/30-tag-checker.yaml \
            --s3-bucket $BUCKET --output-template-file /tmp/30-tag-checker.yaml
          aws cloudformation deploy --stack-name sandbox-tag-checker \
            --template-file /tmp/30-tag-checker.yaml \
            --capabilities CAPABILITY_IAM --tags $TAGS --no-fail-on-empty-changeset
```

Every push to `main` recreates the EC2 instance if you deleted it. That's handy for demos, but delete `sandbox-web` again afterwards to save credits.

### 4. Test it

1. Change something small, e.g. `Timeout: 60` to `90` in the Lambda, and push to `main`.
2. Your repo's **Actions** tab: `lint` and `deploy` should both go green. Screenshot it.
3. Open a pull request with a deliberate error in a template: `lint` should fail and `deploy` should not run. That proves the pipeline protects `main`.
4. **CloudTrail → Event history**, filter by `AssumeRoleWithWebIdentity`: you will see that GitHub signed in, with temporary credentials.
5. Delete the `sandbox-web` stack again.

If it fails with `Not authorized to perform sts:AssumeRoleWithWebIdentity`, the cause is almost always the `GitHubRepo` value: it must be exactly `AlonsoDM/aws-landing-zone-sandbox`, with matching upper and lower case.

# Phase 2 · Account B (Control Tower, us-east-2)

## Sunday 12:00–14:00 · Account B and the Control Tower landing zone

By the end account B exists, emails you before costs grow, and Control Tower has built your landing zone.

### 1. Create account B with the classic sign-up

1. Sign up with **Sign up for AWS (advanced)**, the classic sign-up ([AWS docs](https://docs.aws.amazon.com/accounts/latest/reference/sign-up-for-aws.html)), using the `+mgmt` email. Choose the **Paid plan**: enabling Control Tower would end Free plan credits anyway.
2. Sign in and check that there is a **region selector** at the top right. Switch it to **US East (Ohio) us-east-2**. If there is no region selector, you got the new sign-up by mistake: start again with the advanced one and another email.
3. Top right: your name → **Security credentials** → **Assign MFA device** → Authenticator app. Never create access keys for root.
4. **IAM** → Users → Create user `admin-<yourname>` → tick "Provide user access to the AWS Management Console" → "Attach policies directly" → `AdministratorAccess`. Sign in as it (the "Sign-in URL" in IAM), enable MFA on it, and work as this user from now on.
5. **Budgets** (two, at no cost): a **monthly cost budget of $10** (alerts at 50%, 80%, 100% of actual and 100% of forecasted), and a **daily cost budget of $1** (alert at 100%) to catch mistakes within a day. They cover every account in the organization, because account B pays all their bills.

### 2. Set up the Control Tower landing zone (about 1 h, mostly waiting)

Console → **Control Tower** → **Set up landing zone**. The wizard's screens change between versions; these are the choices that matter, mostly for cost:

| Setting | Choose | Why |
| --- | --- | --- |
| Home Region | **US East (Ohio) us-east-2** | Same region as phase 1 |
| Region deny | **Off** | You write your own region-deny SCP; that is the skill the recruiter wants to see |
| Additional governed regions | **None** | Every governed region multiplies Config cost |
| OUs | Keep **Security**; add an additional OU named **Workloads** | The two OUs of the lab |
| Shared accounts | New **Log Archive** account with the `+log` email, new **Audit** account with the `+audit` email | Required for logging and security roles |
| AWS Config, CloudTrail (centralized logging), security roles, IAM Identity Center | **On** | Account Factory and Identity Center depend on them |
| AWS Backup | **Off** | It needs KMS keys and backup storage |
| KMS encryption | **Off** | $1 per key per month |
| Log retention | Default, or 90 days | Storage is cents either way |

Review, accept, and **Set up landing zone**. It takes 30–60 minutes; do the GitHub Actions block while it runs.

When it finishes:

1. Control Tower → **Organization**: Root → `Security` (Log Archive, Audit) and `Workloads` (empty).
2. **CloudTrail → Trails**: one organization trail, `aws-controltower-BaselineCloudTrail`. Don't add others: a second trail with management events bills a second copy of every event.
3. **Controls library**: filter **Behavior = Preventive** to see the free, SCP-based controls. Don't enable any **Detective** control: each is a billed AWS Config rule.

## Sunday 14:00–15:30 · Account Factory and Identity Center sign-in

By the end you have two workload accounts created by Account Factory, and you sign in to them through one login page with different permissions.

### 1. Create the accounts with Account Factory

1. Control Tower → **Account Factory** → **Network configuration** → Edit: for **Regions for VPC creation**, select none. Nothing in account B needs a VPC, and Control Tower's VPC would only add clutter. Save.
2. **Create account**:
   - Email: `yourname+dev@gmail.com`; display name: `sandbox-dev`.
   - IAM Identity Center user email: your real email; first and last name: yours.
   - Organizational unit: `Workloads`.
3. Wait until it is enrolled (about 20–30 minutes), then repeat for `sandbox-prod` with the `+prod` email and the same Identity Center user. Create them one after the other.
4. Control Tower → **Organization**: both accounts show **Enrolled** under `Workloads`. Screenshot it.

Under the hood, Account Factory is a Service Catalog product: it called Organizations `CreateAccount`, moved the account into the OU, applied the OU's controls and baseline, and gave your Identity Center user admin access. Say exactly that in the interview.

### 2. Sign in with IAM Identity Center

1. You receive an invitation email from Identity Center. Accept it, set a password, and register MFA.
2. Account B console → **IAM Identity Center** → **AWS accounts** → `sandbox-prod`: remove your user's `AWSAdministratorAccess` assignment and assign `AWSReadOnlyAccess` instead. Production gets read-only: least privilege.
3. Open the **AWS access portal URL** (on the Identity Center dashboard; bookmark it). You see `sandbox-dev` with admin and `sandbox-prod` with read-only. Screenshot it.
4. To work in an account, click it in the portal, then its permission set, then open CloudShell there (check the region is us-east-2): CloudShell acts on the account you are signed in to.

### 3. Bonus: landing zone drift (10 min)

1. Account B console → **Organizations** → move `sandbox-prod` out of `Workloads` into the Root, by hand.
2. Control Tower's dashboard reports **drift** within minutes.
3. Move it back into `Workloads` (or use **Re-register OU**) until the warning disappears. Screenshot the drift message: it pairs nicely with the CloudFormation drift test from Saturday.

## Sunday 15:30–18:00 · SCPs, a StackSet, a Tag Policy and Service Catalog

By the end, the `Workloads` OU has your own guardrails on top of Control Tower's, every account in it gets a baseline role automatically, and `sandbox-dev` has a catalog of approved resources.

Work in CloudShell in **account B** (signed in as `admin-<yourname>`). Clone the repo there and set two variables first:

```bash
git clone https://github.com/AlonsoDM/aws-landing-zone-sandbox.git && cd aws-landing-zone-sandbox
ROOT=$(aws organizations list-roots --query 'Roots[0].Id' --output text)
OU_WL=$(aws organizations list-organizational-units-for-parent --parent-id $ROOT \
  --query "OrganizationalUnits[?Name=='Workloads'].Id" --output text)
echo $ROOT $OU_WL
```

### 1. Two real SCPs, tested first (1 h)

SCPs set a ceiling on what any user in an account can do, even an administrator. **They do not affect the management account**, which is why you test them in `sandbox-dev`. Both policies exempt Control Tower's own roles, so Control Tower keeps managing the accounts.

`policies/scp-deny-regions.json` blocks everything outside us-east-2, except global services and Control Tower's roles:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "DenyOutsideUsEast2",
      "Effect": "Deny",
      "NotAction": [
        "iam:*", "organizations:*", "sts:*", "sso:*", "identitystore:*",
        "cloudfront:*", "route53:*", "budgets:*", "ce:*", "support:*",
        "health:*", "account:*", "waf:*", "globalaccelerator:*"
      ],
      "Resource": "*",
      "Condition": {
        "StringNotEquals": { "aws:RequestedRegion": ["us-east-2"] },
        "ArnNotLike": {
          "aws:PrincipalARN": [
            "arn:aws:iam::*:role/AWSControlTowerExecution",
            "arn:aws:iam::*:role/aws-controltower-*",
            "arn:aws:iam::*:role/stacksets-exec-*"
          ]
        }
      }
    }
  ]
}
```

`policies/scp-protect-cloudtrail.json` stops anyone in the OU from turning off or changing any CloudTrail trail:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ProtectCloudTrail",
      "Effect": "Deny",
      "Action": [
        "cloudtrail:StopLogging",
        "cloudtrail:DeleteTrail",
        "cloudtrail:UpdateTrail",
        "cloudtrail:PutEventSelectors"
      ],
      "Resource": "*",
      "Condition": {
        "ArnNotLike": {
          "aws:PrincipalARN": [
            "arn:aws:iam::*:role/AWSControlTowerExecution",
            "arn:aws:iam::*:role/aws-controltower-*"
          ]
        }
      }
    }
  ]
}
```

Control Tower's mandatory controls already protect *its own* trail; yours extends that to any trail someone creates in a workload account.

**Test them first in the IAM Policy Simulator** ([policysim.aws.amazon.com](https://policysim.aws.amazon.com)), signed in to account B:

1. Pick `admin-<yourname>` → "Create New Policy" → paste the regions SCP as if it were a user policy (a Deny behaves the same).
2. Service EC2, action `RunInstances`. Under "Simulation Settings" set `aws:RequestedRegion` = `eu-west-1` → Run: it should say **denied**. Change it to `us-east-2`: **allowed**.
3. Repeat with the CloudTrail SCP and the `StopLogging` action: **denied**. Screenshot both results.

Then create them and attach them to the `Workloads` OU. Control Tower already enabled the SCP policy type, so there is nothing to enable:

```bash
P1=$(aws organizations create-policy --type SERVICE_CONTROL_POLICY --name deny-other-regions \
  --description "us-east-2 only" --content file://policies/scp-deny-regions.json \
  --query 'Policy.PolicySummary.Id' --output text)
P2=$(aws organizations create-policy --type SERVICE_CONTROL_POLICY --name protect-cloudtrail \
  --description "Nobody turns off CloudTrail" --content file://policies/scp-protect-cloudtrail.json \
  --query 'Policy.PolicySummary.Id' --output text)

aws organizations attach-policy --policy-id $P1 --target-id $OU_WL
aws organizations attach-policy --policy-id $P2 --target-id $OU_WL
aws organizations list-policies-for-target --target-id $OU_WL --filter SERVICE_CONTROL_POLICY \
  --query 'Policies[].Name'
```

The last command also shows Control Tower's own SCPs (`aws-guardrails-...`) next to yours. An OU can have at most 5 SCPs, so there is room.

Real test: sign in to `sandbox-dev` through the access portal, open CloudShell and run `aws s3 ls --region eu-west-1` and `aws cloudtrail stop-logging --name anything`. Both should return `AccessDenied ... explicit deny in a service control policy`. Screenshot it.

### 2. A StackSet deployed to an OU (30 min)

A StackSet deploys the same template to every account in an OU, including accounts that join later (for example the next one Account Factory creates). Yours creates a read-only audit role in each account.

`stacksets/baseline-role.yaml`:

```yaml
AWSTemplateFormatVersion: '2010-09-09'
Description: Baseline - read-only audit role in every account
Parameters:
  ManagementAccountId:
    Type: String
Resources:
  AuditorRole:
    Type: AWS::IAM::Role
    Properties:
      RoleName: sandbox-readonly-auditor
      AssumeRolePolicyDocument:
        Version: '2012-10-17'
        Statement:
          - Effect: Allow
            Principal:
              AWS: !Sub arn:aws:iam::${ManagementAccountId}:root
            Action: sts:AssumeRole
      ManagedPolicyArns:
        - arn:aws:iam::aws:policy/ReadOnlyAccess
      Tags:
        - Key: Project
          Value: aws-sandbox
```

```bash
aws cloudformation activate-organizations-access
MGMT=$(aws sts get-caller-identity --query Account --output text)

aws cloudformation create-stack-set --stack-set-name sandbox-baseline \
  --template-body file://stacksets/baseline-role.yaml \
  --permission-model SERVICE_MANAGED \
  --auto-deployment Enabled=true,RetainStacksOnAccountRemoval=false \
  --capabilities CAPABILITY_NAMED_IAM \
  --parameters ParameterKey=ManagementAccountId,ParameterValue=$MGMT

aws cloudformation create-stack-instances --stack-set-name sandbox-baseline \
  --deployment-targets OrganizationalUnitIds=$OU_WL --regions us-east-2

aws cloudformation list-stack-instances --stack-set-name sandbox-baseline
```

When both instances show `CURRENT`, sign in to `sandbox-dev` and check in IAM that `sandbox-readonly-auditor` exists. Bonus: change something on it by hand and run `aws cloudformation detect-stack-set-drift --stack-set-name sandbox-baseline` from account B.

Don't touch the StackSets whose names start with `AWSControlTower`: those belong to Control Tower, and changing them causes landing zone drift.

### 3. Tag Policy (30 min)

A Tag Policy standardizes a tag's values across the organization. `policies/tag-policy.json`:

```json
{
  "tags": {
    "Environment": {
      "tag_key": { "@@assign": "Environment" },
      "tag_value": { "@@assign": ["dev", "prod"] },
      "enforced_for": { "@@assign": ["ec2:security-group"] }
    }
  }
}
```

```bash
aws organizations enable-policy-type --root-id $ROOT --policy-type TAG_POLICY
TP=$(aws organizations create-policy --type TAG_POLICY --name environment-values \
  --description "Environment must be dev or prod" --content file://policies/tag-policy.json \
  --query 'Policy.PolicySummary.Id' --output text)
aws organizations attach-policy --policy-id $TP --target-id $OU_WL
```

Free test in CloudShell in `sandbox-dev`. It has no VPC, so create an empty one for the test (VPCs are free):

```bash
VPC=$(aws ec2 create-vpc --cidr-block 10.99.0.0/16 --query Vpc.VpcId --output text)
aws ec2 create-security-group --group-name tagpolicy-test --description test --vpc-id $VPC \
  --tag-specifications 'ResourceType=security-group,Tags=[{Key=Environment,Value=Testing}]'
```

It should be rejected; with `Value=dev` it should work. Then delete the security group and the VPC (`aws ec2 delete-security-group --group-id <id>`, `aws ec2 delete-vpc --vpc-id $VPC`). If the rejection doesn't happen, check the list of supported resources in the Tag Policies documentation.

Interview tip: a Tag Policy controls **which value** a tag has, but it does not force the tag to exist. That is why you also have the Lambda.

### 4. Service Catalog with tags in `sandbox-dev` (1 h)

Service Catalog lets other teams create resources only from approved templates. It isn't available in account A, so it lives in `sandbox-dev`. Your product is an encrypted, private S3 bucket with the required tags.

`templates/products/s3-bucket-tagged.yaml`:

```yaml
AWSTemplateFormatVersion: '2010-09-09'
Description: Approved product - private, encrypted, tagged S3 bucket
Parameters:
  Owner:
    Type: String
  Environment:
    Type: String
    AllowedValues: [dev, prod]
Resources:
  Bucket:
    Type: AWS::S3::Bucket
    Properties:
      BucketEncryption:
        ServerSideEncryptionConfiguration:
          - ServerSideEncryptionByDefault:
              SSEAlgorithm: AES256
      PublicAccessBlockConfiguration:
        BlockPublicAcls: true
        BlockPublicPolicy: true
        IgnorePublicAcls: true
        RestrictPublicBuckets: true
      Tags:
        - Key: Project
          Value: aws-sandbox
        - Key: Owner
          Value: !Ref Owner
        - Key: Environment
          Value: !Ref Environment
Outputs:
  BucketName:
    Value: !Ref Bucket
```

`templates/40-service-catalog.yaml`. You sign in through Identity Center, so the portfolio is shared with a *pattern* that matches the role Identity Center gives you in this account:

```yaml
AWSTemplateFormatVersion: '2010-09-09'
Description: Service Catalog portfolio with an S3 product and TagOptions
Parameters:
  PrincipalPattern:
    Type: String
    Default: arn:aws:iam:::role/aws-reserved/sso.amazonaws.com/AWSReservedSSO_AWSAdministratorAccess_*
    Description: Who may launch products (your Identity Center admin role)
Resources:
  Portfolio:
    Type: AWS::ServiceCatalog::Portfolio
    Properties:
      DisplayName: Sandbox - approved resources
      ProviderName: Cloud Team
  S3Product:
    Type: AWS::ServiceCatalog::CloudFormationProduct
    Properties:
      Name: Secure S3 bucket
      Owner: Cloud Team
      ProvisioningArtifactParameters:
        - Name: v1
          Info:
            LoadTemplateFromURL: !Sub
              - https://${Bucket}.s3.amazonaws.com/products/s3-bucket-tagged.yaml
              - Bucket: !ImportValue sandbox-ArtifactsBucket
  ProductInPortfolio:
    Type: AWS::ServiceCatalog::PortfolioProductAssociation
    Properties:
      PortfolioId: !Ref Portfolio
      ProductId: !Ref S3Product
  AccessForAdmins:
    Type: AWS::ServiceCatalog::PortfolioPrincipalAssociation
    Properties:
      PortfolioId: !Ref Portfolio
      PrincipalARN: !Ref PrincipalPattern
      PrincipalType: IAM_PATTERN
  CostCenterTag:
    Type: AWS::ServiceCatalog::TagOption
    Properties:
      Key: CostCenter
      Value: sandbox
  CostCenterOnPortfolio:
    Type: AWS::ServiceCatalog::TagOptionAssociation
    Properties:
      ResourceId: !Ref Portfolio
      TagOptionId: !Ref CostCenterTag
```

In CloudShell in `sandbox-dev` (through the access portal), deploy the base stack there too (it provides the bucket that holds the product template), upload the product and deploy the catalog:

```bash
git clone https://github.com/AlonsoDM/aws-landing-zone-sandbox.git && cd aws-landing-zone-sandbox
TAGS="Project=aws-sandbox Owner=<your-name> Environment=dev"

aws cloudformation deploy --stack-name sandbox-base \
  --template-file templates/10-base.yaml \
  --parameter-overrides AlertEmail=<your-email> --tags $TAGS

ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
aws s3 cp templates/products/s3-bucket-tagged.yaml \
  s3://sandbox-artifacts-$ACCOUNT/products/

aws cloudformation deploy --stack-name sandbox-service-catalog \
  --template-file templates/40-service-catalog.yaml --tags $TAGS
```

Test: console → **Service Catalog** → Products → "Secure S3 bucket" → Launch product. Check in S3 that the bucket has the three tags plus `CostCenter=sandbox` from the TagOption. Then terminate the launched product (Provisioned products → Terminate) to leave things clean.

Interview link: Control Tower's Account Factory is itself a Service Catalog product, the same mechanism you just used for a bucket.

## README and architecture diagram (Sunday 18:00–19:30)

The recruiter was clear: what you will show is the repo, its README and a diagram.

### Diagram in the repo

GitHub renders Mermaid directly in the README, with nothing to install. Paste this into `docs/architecture.md` and into the README:

````markdown
```mermaid
flowchart LR
  GH[GitHub Actions] -- OIDC --> ROLE[Deployment role]
  subgraph A[Account A - Free plan, us-east-2]
    ROLE --> CFN[CloudFormation]
    CFN --> NET[VPC, public subnet]
    CFN --> EC2[EC2 nginx + SSM]
    CFN --> LAMBDA[Lambda tag checker] --> SNS[SNS email]
  end
  subgraph B[Account B - Control Tower management, us-east-2]
    CT[Control Tower + Account Factory]
    IC[Identity Center]
    POL[SCPs + Tag Policy]
    SS[StackSet baseline]
  end
  subgraph SEC[OU Security]
    LOG[Log Archive]
    AUD[Audit]
  end
  subgraph WL[OU Workloads]
    DEV[sandbox-dev + Service Catalog]
    PROD[sandbox-prod]
  end
  CT --> SEC
  CT --> WL
  POL -.-> WL
  SS -.-> WL
  IC -.-> DEV
  IC -.-> PROD
```
````

If you want a nicer drawing, use [draw.io](https://app.diagrams.net) with its AWS icon library and export it to `docs/architecture.png`.

### README structure

1. **Title and one line**: "Multi-account AWS sandbox with Control Tower, IaC, OIDC-based CI/CD and SCP governance".
2. **Diagram** (the Mermaid above).
3. **What it demonstrates**: one bullet per item on the recruiter's list (Budgets, Control Tower with OUs and Account Factory accounts, Identity Center, SCPs, CloudFormation and drift, StackSet, Service Catalog and tags, GitHub Actions with OIDC).
4. **Design decisions**: why two accounts (the new sign-up's limits and the Free Tier rule), why one region, why no detective controls, why SSM instead of SSH, why OIDC.
5. **Table: what Control Tower set up vs. what I added on top** (Control Tower: OUs, Log Archive and Audit, org trail, Config, Identity Center, Account Factory, mandatory controls; you: region and CloudTrail SCPs, Tag Policy, StackSet baseline, Service Catalog, workloads, CI/CD).
6. **How to deploy it**: the OIDC role bootstrap, then `git push`.
7. **Evidence**: screenshots (Budgets, credits, green Actions run, drift, Control Tower organization view, access portal, Policy Simulator, the SCP `AccessDenied`, the Lambda email) in `docs/screenshots/`.
8. **Costs**: credits used in account A, real spend in account B, and how you kept both under control.
9. **Cleanup** and **next steps**.

Don't commit real account IDs, emails or ARNs: use `<ACCOUNT_ID>` in examples.

## Cleanup so you don't pay

**Account A** can't charge you, but EC2 uses credits: delete `sandbox-web` whenever you are not showing it. The rest (Lambda, SNS, the network) costs nothing and can stay for demos.

```bash
aws cloudformation delete-stack --stack-name sandbox-web
```

**Account B** costs real money only through Control Tower's AWS Config (about $1–4 per month). Keeping it for interviews is fine; check **Cost Explorer** grouped by service a few days after the weekend to see your real number.

To remove everything in account A, in this order:

```bash
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
for s in sandbox-tag-checker sandbox-web sandbox-network; do
  aws cloudformation delete-stack --stack-name $s
  aws cloudformation wait stack-delete-complete --stack-name $s
done
aws s3 rm s3://sandbox-artifacts-$ACCOUNT --recursive
aws cloudformation delete-stack --stack-name sandbox-base
aws cloudformation delete-stack --stack-name sandbox-github-oidc
```

To remove everything in account B:

1. In `sandbox-dev`: Service Catalog → Provisioned products → terminate any launched product, then delete `sandbox-service-catalog`, empty the `sandbox-artifacts-<id>` bucket and delete `sandbox-base`.
2. In account B: delete the StackSet instances (`delete-stack-instances` with the OU and `--no-retain-stacks`), then the StackSet.
3. Detach and delete your two SCPs and the Tag Policy.
4. Control Tower → **Landing zone settings** → **Decommission**. It removes the resources Control Tower deployed, but keeps the organization, the OUs, the accounts and the log bucket. Afterwards, open **AWS Config → Settings** in each member account and confirm recording is off.
5. To stop all charges for good, close the member accounts: Organizations → the account → **Close**. They stay suspended for 90 days and AWS limits how many you can close per month; an empty account with no recording costs nothing, so there is no rush.

Final check, the next day and again a week later: **Billing → Bills** and **Cost Explorer** in both accounts. Keep the Budgets on permanently.

## How to present it in an interview

Open with the diagram, tell the story in one minute, then let them ask questions. An example pitch:

> "I built an AWS sandbox governed like a small company. Workloads are modular CloudFormation, deployed by GitHub Actions through OIDC with no access keys, in an account that runs on Free Tier credits. Governance lives in a second account with Control Tower: a Security OU with Log Archive and Audit, a Workloads OU with dev and prod accounts from Account Factory, and Identity Center sign-in. On top of that I added two SCPs I tested first in the Policy Simulator, a Tag Policy, a StackSet baseline and a Service Catalog product, plus a Python Lambda that flags untagged resources. Total real spend was a few dollars, because I designed for cost from day one."

Likely questions and the key idea of your answer:

| Question | Key idea of your answer |
| --- | --- |
| Why two accounts? | AWS's new sign-up gives a simplified account without Organizations or Control Tower, and joining an organization ends Free Tier credits. So the workloads stayed on credits, and governance went to a separate paid account. |
| What does Control Tower add over plain Organizations? | It builds the landing zone for you: Log Archive and Audit accounts, an org trail, Config, Identity Center, a controls library and Account Factory, plus drift detection on that setup. Underneath it's still Organizations, SCPs, StackSets and Service Catalog. |
| What did Control Tower cost you? | Control Tower is free; AWS Config, which it turns on, bills per configuration change. One governed region, few resources and no detective controls kept it to a few dollars a month. |
| Why OIDC instead of access keys? | Temporary credentials per run, nothing that can leak, and trust is limited to the `main` branch of one repo. |
| Does an SCP grant permissions? | No. It only sets a maximum; permissions still come from IAM. It also doesn't affect the management account. |
| Why do your SCPs exempt `AWSControlTowerExecution`? | Control Tower uses that role to manage enrolled accounts; denying it would break Control Tower and cause drift. |
| What is drift and how do you handle it? | A manual change outside the tool that owns it. CloudFormation drift detection for stacks, Control Tower's drift report for the landing zone. The rule is to fix it in code, not in the console. |
| How do you get into the EC2 instance without SSH? | SSM Session Manager with an instance role; port 22 stays closed. |
| Aren't the Tag Policy and the Lambda the same thing? | The Tag Policy standardizes values; the Lambda finds missing tags. They complement each other. |
| What would you improve? | Put the workloads inside the organization (in `sandbox-dev`) once credits don't matter, Customizations for Control Tower or Account Factory for Terraform, a deployment role with fewer permissions, and multi-region. |

Have these ready to show: the repo and its README, the green Actions tab, the Control Tower organization view, the diagram, and screenshots of the drift, the Policy Simulator and the SCP `AccessDenied`.
