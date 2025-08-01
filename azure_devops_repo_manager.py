#!/usr/bin/env python3
"""
Azure DevOps Repository Manager

This script creates a new repository in Azure DevOps and manages its permissions by:
1. Creating a new Git repository in a specified project
2. Removing the generic "Contributors" group permissions
3. Adding a specific user with exclusive access to the repository

Requirements:
- requests library (pip install requests)
- Azure DevOps Personal Access Token with appropriate permissions
- Organization name, project name/ID, and target user email/ID

Usage:
    python azure_devops_repo_manager.py --config config.json
    
    Or set environment variables:
    export AZURE_DEVOPS_PAT="your_personal_access_token"
    export AZURE_DEVOPS_ORG="your_organization"
    export AZURE_DEVOPS_PROJECT="your_project"
    export TARGET_USER_EMAIL="user@example.com"
    export REPO_NAME="new-repository-name"
    
    python azure_devops_repo_manager.py
"""

import os
import sys
import json
import argparse
import logging
from typing import Dict, Any, Optional
import requests
from requests.auth import HTTPBasicAuth
import base64


class AzureDevOpsRepoManager:
    """Manages Azure DevOps repository creation and permissions."""
    
    def __init__(self, organization: str, personal_access_token: str):
        """
        Initialize the Azure DevOps repository manager.
        
        Args:
            organization: Azure DevOps organization name
            personal_access_token: Personal Access Token with appropriate permissions
        """
        self.organization = organization
        self.pat = personal_access_token
        self.base_url = f"https://dev.azure.com/{organization}"
        self.api_version = "7.2-preview.2"
        
        self.auth = HTTPBasicAuth('', personal_access_token)
        
        self.session = requests.Session()
        self.session.auth = self.auth
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        })
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)

    def get_project_id(self, project_name: str) -> Optional[str]:
        """
        Get project ID from project name.
        
        Args:
            project_name: Name or ID of the project
            
        Returns:
            Project ID if found, None otherwise
        """
        try:
            url = f"{self.base_url}/_apis/projects/{project_name}"
            params = {'api-version': self.api_version}
            
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            project_data = response.json()
            return project_data['id']
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Failed to get project ID for '{project_name}': {e}")
            return None

    def create_repository(self, project_id: str, repo_name: str) -> Optional[Dict[str, Any]]:
        """
        Create a new Git repository in the specified project.
        
        Args:
            project_id: ID of the project where repository will be created
            repo_name: Name of the new repository
            
        Returns:
            Repository data if successful, None otherwise
        """
        try:
            url = f"{self.base_url}/{project_id}/_apis/git/repositories"
            params = {'api-version': self.api_version}
            
            payload = {
                "name": repo_name,
                "project": {
                    "id": project_id
                }
            }
            
            self.logger.info(f"Creating repository '{repo_name}' in project '{project_id}'...")
            response = self.session.post(url, params=params, json=payload)
            response.raise_for_status()
            
            repo_data = response.json()
            self.logger.info(f"Repository created successfully. ID: {repo_data['id']}")
            return repo_data
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Failed to create repository '{repo_name}': {e}")
            if hasattr(e, 'response') and e.response is not None:
                self.logger.error(f"Response content: {e.response.text}")
            return None

    def get_security_namespaces(self) -> Optional[Dict[str, Any]]:
        """
        Get security namespaces to find the Git repository namespace.
        
        Returns:
            Security namespaces data if successful, None otherwise
        """
        try:
            url = f"https://vssps.dev.azure.com/{self.organization}/_apis/securitynamespaces"
            params = {'api-version': self.api_version}
            
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            return response.json()
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Failed to get security namespaces: {e}")
            return None

    def get_git_repository_namespace_id(self) -> Optional[str]:
        """
        Get the namespace ID for Git repositories.
        
        Returns:
            Namespace ID for Git repositories if found, None otherwise
        """
        namespaces = self.get_security_namespaces()
        if not namespaces:
            return None
            
        for namespace in namespaces.get('value', []):
            if namespace.get('name') == 'Git Repositories':
                return namespace['namespaceId']
                
        self.logger.error("Git Repositories namespace not found")
        return None

    def get_access_control_lists(self, namespace_id: str, repo_id: str) -> Optional[Dict[str, Any]]:
        """
        Get access control lists for the repository.
        
        Args:
            namespace_id: Security namespace ID
            repo_id: Repository ID
            
        Returns:
            Access control lists if successful, None otherwise
        """
        try:
            security_token = f"repoV2/{repo_id}"
            
            url = f"https://vssps.dev.azure.com/{self.organization}/_apis/accesscontrollists/{namespace_id}"
            params = {
                'api-version': self.api_version,
                'token': security_token
            }
            
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            return response.json()
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Failed to get access control lists: {e}")
            return None

    def get_user_descriptor(self, user_email: str) -> Optional[str]:
        """
        Get user descriptor from email address.
        
        Args:
            user_email: Email address of the user
            
        Returns:
            User descriptor if found, None otherwise
        """
        try:
            url = f"https://vssps.dev.azure.com/{self.organization}/_apis/identities"
            params = {
                'api-version': self.api_version,
                'searchFilter': 'MailAddress',
                'filterValue': user_email
            }
            
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            identities = response.json()
            if identities.get('count', 0) > 0:
                return identities['value'][0]['descriptor']
            else:
                self.logger.error(f"User with email '{user_email}' not found")
                return None
                
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Failed to get user descriptor for '{user_email}': {e}")
            return None

    def get_contributors_group_descriptor(self, project_id: str) -> Optional[str]:
        """
        Get the descriptor for the Contributors group in the project.
        
        Args:
            project_id: Project ID
            
        Returns:
            Contributors group descriptor if found, None otherwise
        """
        try:
            url = f"https://vssps.dev.azure.com/{self.organization}/_apis/graph/groups"
            params = {
                'api-version': self.api_version,
                'scopeDescriptor': f'scp.{project_id}'
            }
            
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            groups = response.json()
            for group in groups.get('value', []):
                if 'Contributors' in group.get('displayName', ''):
                    return group['descriptor']
                    
            self.logger.error("Contributors group not found")
            return None
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Failed to get Contributors group descriptor: {e}")
            return None

    def remove_permissions(self, namespace_id: str, repo_id: str, descriptor: str) -> bool:
        """
        Remove permissions for a specific descriptor (user or group).
        
        Args:
            namespace_id: Security namespace ID
            repo_id: Repository ID
            descriptor: User or group descriptor
            
        Returns:
            True if successful, False otherwise
        """
        try:
            security_token = f"repoV2/{repo_id}"
            
            url = f"https://vssps.dev.azure.com/{self.organization}/_apis/accesscontrolentries/{namespace_id}"
            params = {
                'api-version': self.api_version,
                'token': security_token,
                'descriptors': descriptor
            }
            
            response = self.session.delete(url, params=params)
            response.raise_for_status()
            
            self.logger.info(f"Permissions removed for descriptor: {descriptor}")
            return True
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Failed to remove permissions for descriptor '{descriptor}': {e}")
            return False

    def set_user_permissions(self, namespace_id: str, repo_id: str, user_descriptor: str) -> bool:
        """
        Set full permissions for a specific user on the repository.
        
        Args:
            namespace_id: Security namespace ID
            repo_id: Repository ID
            user_descriptor: User descriptor
            
        Returns:
            True if successful, False otherwise
        """
        try:
            security_token = f"repoV2/{repo_id}"
            
            allow_permissions = 8191  # Full control (all permissions)
            deny_permissions = 0      # No denied permissions
            
            url = f"https://vssps.dev.azure.com/{self.organization}/_apis/accesscontrolentries/{namespace_id}"
            params = {'api-version': self.api_version}
            
            payload = {
                "token": security_token,
                "merge": True,
                "accessControlEntries": [
                    {
                        "descriptor": user_descriptor,
                        "allow": allow_permissions,
                        "deny": deny_permissions
                    }
                ]
            }
            
            response = self.session.post(url, params=params, json=payload)
            response.raise_for_status()
            
            self.logger.info(f"Full permissions granted to user: {user_descriptor}")
            return True
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Failed to set permissions for user '{user_descriptor}': {e}")
            if hasattr(e, 'response') and e.response is not None:
                self.logger.error(f"Response content: {e.response.text}")
            return False

    def manage_repository_permissions(self, repo_data: Dict[str, Any], target_user_email: str) -> bool:
        """
        Manage repository permissions by removing Contributors and adding specific user.
        
        Args:
            repo_data: Repository data from creation
            target_user_email: Email of the user to grant exclusive access
            
        Returns:
            True if successful, False otherwise
        """
        repo_id = repo_data['id']
        project_id = repo_data['project']['id']
        
        namespace_id = self.get_git_repository_namespace_id()
        if not namespace_id:
            return False
            
        user_descriptor = self.get_user_descriptor(target_user_email)
        if not user_descriptor:
            return False
            
        contributors_descriptor = self.get_contributors_group_descriptor(project_id)
        if not contributors_descriptor:
            self.logger.warning("Could not find Contributors group - may not exist or already removed")
        else:
            if not self.remove_permissions(namespace_id, repo_id, contributors_descriptor):
                self.logger.warning("Failed to remove Contributors group permissions")
        
        if not self.set_user_permissions(namespace_id, repo_id, user_descriptor):
            return False
            
        self.logger.info("Repository permissions configured successfully")
        return True

    def create_repository_with_exclusive_access(self, project_name: str, repo_name: str, target_user_email: str) -> Optional[Dict[str, Any]]:
        """
        Create a repository and configure it with exclusive access for a specific user.
        
        Args:
            project_name: Name or ID of the project
            repo_name: Name of the new repository
            target_user_email: Email of the user to grant exclusive access
            
        Returns:
            Repository data if successful, None otherwise
        """
        project_id = self.get_project_id(project_name)
        if not project_id:
            return None
            
        repo_data = self.create_repository(project_id, repo_name)
        if not repo_data:
            return None
            
        if not self.manage_repository_permissions(repo_data, target_user_email):
            self.logger.error("Repository created but permission configuration failed")
            return repo_data
            
        self.logger.info(f"Repository '{repo_name}' created successfully with exclusive access for '{target_user_email}'")
        return repo_data


def load_config_from_file(config_file: str) -> Dict[str, str]:
    """Load configuration from JSON file."""
    try:
        with open(config_file, 'r') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        logging.error(f"Failed to load config file '{config_file}': {e}")
        return {}


def load_config_from_env() -> Dict[str, str]:
    """Load configuration from environment variables."""
    return {
        'personal_access_token': os.getenv('AZURE_DEVOPS_PAT', ''),
        'organization': os.getenv('AZURE_DEVOPS_ORG', ''),
        'project': os.getenv('AZURE_DEVOPS_PROJECT', ''),
        'target_user_email': os.getenv('TARGET_USER_EMAIL', ''),
        'repo_name': os.getenv('REPO_NAME', '')
    }


def validate_config(config: Dict[str, str]) -> bool:
    """Validate that all required configuration is present."""
    required_fields = ['personal_access_token', 'organization', 'project', 'target_user_email', 'repo_name']
    
    for field in required_fields:
        if not config.get(field):
            logging.error(f"Missing required configuration: {field}")
            return False
            
    return True


def main():
    """Main function to handle command line arguments and execute the script."""
    parser = argparse.ArgumentParser(
        description='Create Azure DevOps repository with exclusive user access',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python azure_devops_repo_manager.py --config config.json
    
    export AZURE_DEVOPS_PAT="your_pat_token"
    export AZURE_DEVOPS_ORG="your_organization"
    export AZURE_DEVOPS_PROJECT="your_project"
    export TARGET_USER_EMAIL="user@example.com"
    export REPO_NAME="new-repo"
    python azure_devops_repo_manager.py
    
    python azure_devops_repo_manager.py \\
        --pat "your_pat_token" \\
        --org "your_organization" \\
        --project "your_project" \\
        --user "user@example.com" \\
        --repo "new-repo"
        """
    )
    
    parser.add_argument('--config', help='Path to JSON configuration file')
    parser.add_argument('--pat', help='Azure DevOps Personal Access Token')
    parser.add_argument('--org', help='Azure DevOps organization name')
    parser.add_argument('--project', help='Project name or ID')
    parser.add_argument('--user', help='Target user email address')
    parser.add_argument('--repo', help='Repository name to create')
    parser.add_argument('--dry-run', action='store_true', help='Show what would be done without making changes')
    parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose logging')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    config = {}
    
    if args.config:
        config = load_config_from_file(args.config)
    else:
        config = load_config_from_env()
    
    if args.pat:
        config['personal_access_token'] = args.pat
    if args.org:
        config['organization'] = args.org
    if args.project:
        config['project'] = args.project
    if args.user:
        config['target_user_email'] = args.user
    if args.repo:
        config['repo_name'] = args.repo
    
    if not validate_config(config):
        print("\nConfiguration example (config.json):")
        print(json.dumps({
            "personal_access_token": "your_personal_access_token_here",
            "organization": "your_organization_name",
            "project": "your_project_name_or_id",
            "target_user_email": "user@example.com",
            "repo_name": "new-repository-name"
        }, indent=2))
        sys.exit(1)
    
    if args.dry_run:
        print("DRY RUN MODE - No changes will be made")
        print(f"Would create repository '{config['repo_name']}' in project '{config['project']}'")
        print(f"Would remove Contributors group permissions")
        print(f"Would grant exclusive access to '{config['target_user_email']}'")
        return
    
    try:
        manager = AzureDevOpsRepoManager(
            organization=config['organization'],
            personal_access_token=config['personal_access_token']
        )
        
        repo_data = manager.create_repository_with_exclusive_access(
            project_name=config['project'],
            repo_name=config['repo_name'],
            target_user_email=config['target_user_email']
        )
        
        if repo_data:
            print(f"\nRepository created successfully!")
            print(f"Repository ID: {repo_data['id']}")
            print(f"Repository URL: {repo_data['remoteUrl']}")
            print(f"Web URL: {repo_data.get('webUrl', 'N/A')}")
        else:
            print("Failed to create repository")
            sys.exit(1)
            
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
