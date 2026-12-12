# AWS landing zone sandbox

Lab goals (the full walkthrough is in `guide.md`):

- AWS Budgets alerts set at low thresholds from day one.
- Control Tower landing zone with 2 OUs (Security, Workloads) and 2 accounts created via Account Factory (`sandbox-dev`, `sandbox-prod`), with access managed through IAM Identity Center (SSO).
- SCPs (Service Control Policies): a few practical policies, such as restricting AWS regions and preventing the disabling of CloudTrail, validated beforehand using the IAM Policy Simulator.
- CloudFormation: modular templates, a StackSet deployed to an OU, and a drift detection test (manually modifying a resource to trigger detection).
- Service Catalog and tagging: a product defined in Service Catalog, Tag Policies, and a Python-based Lambda function that alerts when resources are found without tags.
- GitHub Actions for deployment, using OIDC authentication instead of static access keys.

Account layout (two accounts, one region: `us-east-2`):

- Account A: the user's account from "Sign up for AWS (new)", Free plan with credits, locked to us-east-2. It does NOT support Organizations, Control Tower, Identity Center or Service Catalog, and IAM users can't use the console (sign-in is an AWS Builder ID). Holds phase 1: Budgets, CloudFormation (base, network, EC2), drift, tag-checker Lambda, GitHub OIDC role. Never activate its "advanced features" (irreversible) and never join it to an organization (ends credits).
- Account B: a separate account from "Sign up for AWS (advanced)", paid plan, Control Tower management account, home region us-east-2. Holds phase 2: Control Tower, Account Factory accounts, Identity Center, SCPs, StackSet, Tag Policy; Service Catalog lives in its `sandbox-dev` member account.

Constraints:

- Keep cost to a few dollars: account A runs on credits; account B's only real cost is Control Tower's AWS Config (~$1–4/month). No EC2 in account B.
- Control Tower: only governed region us-east-2; no detective controls, no AWS Backup, no KMS encryption. Custom SCPs must exempt `AWSControlTowerExecution` and `aws-controltower-*` roles.
- No NAT Gateway, Load Balancer, RDS or EKS. EC2 is `t4g.micro` and its stack is deleted between sessions.
- No long-lived access keys, locally or in GitHub. Use CloudShell, and OIDC for GitHub Actions.
- GitHub repo: `AlonsoDM/aws-landing-zone-sandbox` (the OIDC trust policy must match this exactly).
- Editor is Zed (no AWS Toolkit); use the AWS CLI and CloudShell.
