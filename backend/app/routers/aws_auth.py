"""
AWS Authentication router for role assumption and credential management
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import os
import boto3
import json
from datetime import datetime
from typing import Optional

router = APIRouter()

class AssumeRoleRequest(BaseModel):
    role_arn: str
    session_name: Optional[str] = "kubernetes-accelerator-session"
    external_id: Optional[str] = None
    duration_seconds: Optional[int] = 3600  # 1 hour default

class AssumeRoleResponse(BaseModel):
    success: bool
    message: str
    access_key_id: Optional[str] = None
    expires_at: Optional[str] = None
    account_id: Optional[str] = None
    role_name: Optional[str] = None

@router.post("/assume-role", response_model=AssumeRoleResponse)
async def assume_role_and_update_env(request: AssumeRoleRequest):
    """
    Assume an AWS role and update the .env file with temporary credentials
    """
    try:
        print(f"🎭 Attempting to assume role: {request.role_arn}")
        
        # Create STS client using current AWS credentials
        # This assumes you have some base AWS credentials configured
        try:
            # Try to create STS client - this will use AWS credential chain
            # (environment vars, ~/.aws/credentials, IAM roles, etc.)
            sts_client = boto3.client('sts')
            
            # Check what identity we're currently using
            current_identity = sts_client.get_caller_identity()
            current_arn = current_identity.get('Arn', '')
            
            print(f"🔍 Current AWS identity: {current_arn}")
            
            # Check if we're trying to assume the same role we're already using
            if 'assumed-role' in current_arn and request.role_arn in current_arn:
                raise HTTPException(
                    status_code=400,
                    detail=f"Cannot assume the same role you're already using. "
                           f"Current identity: {current_arn}. "
                           f"To assume roles, you need to use different base credentials (like your AWS user account) "
                           f"rather than an already-assumed role."
                )
                
        except HTTPException:
            # Re-raise our custom HTTP exceptions
            raise
        except Exception as e:
            raise HTTPException(
                status_code=400, 
                detail=f"Failed to create AWS STS client. Please ensure you have base AWS credentials configured "
                       f"(not an already-assumed role). Error: {str(e)}"
            )
        
        # Prepare assume role parameters
        assume_role_params = {
            'RoleArn': request.role_arn,
            'RoleSessionName': request.session_name,
            'DurationSeconds': request.duration_seconds
        }
        
        # Add external ID if provided
        if request.external_id:
            assume_role_params['ExternalId'] = request.external_id
        
        # Perform the assume role operation
        try:
            response = sts_client.assume_role(**assume_role_params)
            credentials = response['Credentials']
            
            access_key_id = credentials['AccessKeyId']
            secret_access_key = credentials['SecretAccessKey']
            session_token = credentials['SessionToken']
            expiration = credentials['Expiration']
            
            print(f"✅ Successfully assumed role")
            print(f"   Access Key: {access_key_id[:8]}...")
            print(f"   Expires: {expiration}")
            
        except Exception as e:
            error_msg = str(e)
            if "AccessDenied" in error_msg:
                # Check if it's the circular role assumption issue
                if "is not authorized to perform: sts:AssumeRole" in error_msg:
                    raise HTTPException(
                        status_code=403,
                        detail=f"Access denied when assuming role. This usually means:\n"
                               f"1. You're trying to assume the same role you're already using (circular reference)\n"
                               f"2. The role doesn't trust your current AWS identity\n"
                               f"3. External ID is required but not provided or incorrect\n\n"
                               f"Current situation: {error_msg}\n\n"
                               f"Solution: Use your original AWS user credentials (not assumed role) as base credentials "
                               f"for the backend, then assume different roles from there."
                    )
                else:
                    raise HTTPException(
                        status_code=403,
                        detail=f"Access denied when assuming role. Check if the role trusts your current AWS identity and verify external ID if required: {error_msg}"
                    )
            elif "InvalidParameterValue" in error_msg:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid role ARN or parameters: {error_msg}"
                )
            else:
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to assume role: {error_msg}"
                )
        
        # Extract account ID and role name for response
        try:
            # Parse role ARN: arn:aws:iam::123456789012:role/RoleName
            arn_parts = request.role_arn.split(':')
            account_id = arn_parts[4] if len(arn_parts) > 4 else None
            role_name = arn_parts[5].split('/')[-1] if len(arn_parts) > 5 else None
        except:
            account_id = None
            role_name = None
        
        # Update .env file
        env_file_path = ".env"
        try:
            update_env_file(
                env_file_path,
                access_key_id,
                secret_access_key,
                session_token,
                account_id
            )
            print(f"✅ Updated {env_file_path} with new credentials")
            
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to update .env file: {str(e)}"
            )
        
        return AssumeRoleResponse(
            success=True,
            message=f"Successfully assumed role and updated credentials. Expires at {expiration}",
            access_key_id=access_key_id[:8] + "...",  # Only show first 8 chars for security
            expires_at=expiration.isoformat(),
            account_id=account_id,
            role_name=role_name
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        print(f"❌ Unexpected error in assume_role_and_update_env: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error: {str(e)}"
        )

def update_env_file(file_path: str, access_key_id: str, secret_access_key: str, session_token: str, account_id: Optional[str] = None):
    """
    Update the .env file with new AWS credentials
    """
    # Read current .env file
    env_lines = []
    if os.path.exists(file_path):
        with open(file_path, 'r') as f:
            env_lines = f.readlines()
    
    # Track which keys we've updated
    updated_keys = {
        "AWS_ACCESS_KEY_ID": False,
        "AWS_SECRET_ACCESS_KEY": False,
        "AWS_SESSION_TOKEN": False,
        "AWS_ACCOUNT_ID": False
    }
    
    # Update existing lines
    updated_lines = []
    for line in env_lines:
        line = line.rstrip()
        
        if line.startswith("AWS_ACCESS_KEY_ID=") or line.startswith("# AWS_ACCESS_KEY_ID="):
            updated_lines.append(f"AWS_ACCESS_KEY_ID={access_key_id}\n")
            updated_keys["AWS_ACCESS_KEY_ID"] = True
        elif line.startswith("AWS_SECRET_ACCESS_KEY=") or line.startswith("# AWS_SECRET_ACCESS_KEY="):
            updated_lines.append(f"AWS_SECRET_ACCESS_KEY={secret_access_key}\n")
            updated_keys["AWS_SECRET_ACCESS_KEY"] = True
        elif line.startswith("AWS_SESSION_TOKEN=") or line.startswith("# AWS_SESSION_TOKEN="):
            updated_lines.append(f"AWS_SESSION_TOKEN={session_token}\n")
            updated_keys["AWS_SESSION_TOKEN"] = True
        elif line.startswith("AWS_ACCOUNT_ID=") or line.startswith("# AWS_ACCOUNT_ID="):
            if account_id:
                updated_lines.append(f"AWS_ACCOUNT_ID={account_id}\n")
                updated_keys["AWS_ACCOUNT_ID"] = True
            else:
                updated_lines.append(line + "\n")  # Keep existing account ID
        else:
            updated_lines.append(line + "\n")
    
    # Add any missing keys at the end
    if not updated_keys["AWS_ACCESS_KEY_ID"]:
        updated_lines.append(f"AWS_ACCESS_KEY_ID={access_key_id}\n")
    if not updated_keys["AWS_SECRET_ACCESS_KEY"]:
        updated_lines.append(f"AWS_SECRET_ACCESS_KEY={secret_access_key}\n")
    if not updated_keys["AWS_SESSION_TOKEN"]:
        updated_lines.append(f"AWS_SESSION_TOKEN={session_token}\n")
    if not updated_keys["AWS_ACCOUNT_ID"] and account_id:
        updated_lines.append(f"AWS_ACCOUNT_ID={account_id}\n")
    
    # Write back to .env file
    with open(file_path, 'w') as f:
        f.writelines(updated_lines)

@router.get("/current-credentials")
async def get_current_credentials():
    """
    Get information about currently configured AWS credentials
    """
    try:
        from app.services.build_and_push import check_aws_credentials, get_aws_session
        
        # Check if credentials are valid
        credentials_valid = check_aws_credentials()
        
        if not credentials_valid:
            return {
                "valid": False,
                "message": "No valid AWS credentials found"
            }
        
        # Get current identity
        session = get_aws_session()
        sts_client = session.client('sts')
        identity = sts_client.get_caller_identity()
        
        # Check environment variables
        aws_access_key = os.getenv('AWS_ACCESS_KEY_ID', '')
        aws_session_token = os.getenv('AWS_SESSION_TOKEN', '')
        aws_account_id = os.getenv('AWS_ACCOUNT_ID', '')
        aws_region = os.getenv('AWS_DEFAULT_REGION', '')
        
        # Determine credential type
        credential_type = "unknown"
        role_info = None
        
        arn = identity.get('Arn', '')
        if 'assumed-role' in arn:
            credential_type = "assumed-role"
            # Extract role name from ARN
            try:
                role_info = arn.split('/')[-2] if '/' in arn else None
            except:
                role_info = None
        elif aws_access_key.startswith('AKIA'):
            credential_type = "long-term"
        elif aws_access_key.startswith('ASIA'):
            credential_type = "temporary"
        
        return {
            "valid": True,
            "credential_type": credential_type,
            "account_id": identity.get('Account'),
            "user_arn": arn,
            "role_name": role_info,
            "region": aws_region,
            "access_key_preview": aws_access_key[:8] + "..." if aws_access_key else "Not set",
            "has_session_token": bool(aws_session_token),
            "env_account_id": aws_account_id
        }
        
    except Exception as e:
        return {
            "valid": False,
            "error": str(e)
        }

@router.post("/clear-credentials")
async def clear_credentials():
    """
    Clear AWS credentials from .env file
    """
    try:
        env_file_path = ".env"
        
        if not os.path.exists(env_file_path):
            return {"message": "No .env file found"}
        
        # Read current .env file
        with open(env_file_path, 'r') as f:
            env_lines = f.readlines()
        
        # Comment out credential lines
        updated_lines = []
        cleared_count = 0
        
        for line in env_lines:
            line = line.rstrip()
            
            if line.startswith("AWS_ACCESS_KEY_ID="):
                updated_lines.append(f"# {line}\n")
                cleared_count += 1
            elif line.startswith("AWS_SECRET_ACCESS_KEY="):
                updated_lines.append(f"# {line}\n")
                cleared_count += 1
            elif line.startswith("AWS_SESSION_TOKEN="):
                updated_lines.append(f"# {line}\n")
                cleared_count += 1
            else:
                updated_lines.append(line + "\n")
        
        # Write back to .env file
        with open(env_file_path, 'w') as f:
            f.writelines(updated_lines)
        
        return {
            "success": True,
            "message": f"Cleared {cleared_count} credential entries from .env file"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to clear credentials: {str(e)}"
        )
