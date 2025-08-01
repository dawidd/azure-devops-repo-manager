# Azure DevOps Repository Manager

A Python script to create Azure DevOps repositories and manage their permissions by removing the generic Contributors group and granting exclusive access to a specific user.

## Features

- **Repository Creation**: Creates a new Git repository in an Azure DevOps project
- **Permission Management**: Removes generic "Contributors" group permissions
- **Exclusive Access**: Grants full repository access to a specific user
- **Flexible Configuration**: Supports configuration via JSON file, environment variables, or command line arguments
- **Error Handling**: Comprehensive error handling and logging
- **Dry Run Mode**: Test the script without making actual changes

## Prerequisites

1. **Azure DevOps Personal Access Token (PAT)** with the following scopes:
   - `Code (read & write)` - for repository creation
   - `Project and team (read)` - for project access
   - `Identity (read)` - for user lookup
   - `Security (manage)` - for permission management

2. **Python 3.6+** with the `requests` library

## Installation

1. Install required dependencies:
```bash
pip install -r requirements.txt
```

2. Copy the example configuration file:
```bash
cp config.json.example config.json
```

3. Edit `config.json` with your Azure DevOps details:
```json
{
  "personal_access_token": "your_personal_access_token_here",
  "organization": "your_organization_name",
  "project": "your_project_name_or_id",
  "target_user_email": "user@example.com",
  "repo_name": "new-repository-name"
}
```

## Usage

### Method 1: Using Configuration File

```bash
python azure_devops_repo_manager.py --config config.json
```

### Method 2: Using Environment Variables

```bash
export AZURE_DEVOPS_PAT="your_personal_access_token"
export AZURE_DEVOPS_ORG="your_organization"
export AZURE_DEVOPS_PROJECT="your_project"
export TARGET_USER_EMAIL="user@example.com"
export REPO_NAME="new-repository-name"

python azure_devops_repo_manager.py
```

### Method 3: Using Command Line Arguments

```bash
python azure_devops_repo_manager.py \
    --pat "your_personal_access_token" \
    --org "your_organization" \
    --project "your_project" \
    --user "user@example.com" \
    --repo "new-repository-name"
```

### Dry Run Mode

Test the script without making actual changes:

```bash
python azure_devops_repo_manager.py --config config.json --dry-run
```

### Verbose Logging

Enable detailed logging for troubleshooting:

```bash
python azure_devops_repo_manager.py --config config.json --verbose
```

## Configuration Parameters

| Parameter | Description | Required |
|-----------|-------------|----------|
| `personal_access_token` | Azure DevOps Personal Access Token | Yes |
| `organization` | Azure DevOps organization name | Yes |
| `project` | Project name or ID where repository will be created | Yes |
| `target_user_email` | Email address of user to grant exclusive access | Yes |
| `repo_name` | Name of the new repository to create | Yes |

## How It Works

1. **Authentication**: Uses Personal Access Token for Azure DevOps API authentication
2. **Project Lookup**: Resolves project name to project ID
3. **Repository Creation**: Creates a new Git repository using the Azure DevOps REST API
4. **Security Namespace**: Identifies the Git repository security namespace
5. **Permission Removal**: Removes the "Contributors" group permissions from the repository
6. **User Access**: Grants full repository permissions to the specified user
7. **Verification**: Logs all operations and provides detailed feedback

## API Endpoints Used

- **Repository Creation**: `POST /_apis/git/repositories`
- **Security Namespaces**: `GET /_apis/securitynamespaces`
- **Access Control Lists**: `GET /_apis/accesscontrollists/{namespaceId}`
- **User Identity**: `GET /_apis/identities`
- **Group Management**: `GET /_apis/graph/groups`
- **Permission Management**: `POST/DELETE /_apis/accesscontrolentries/{namespaceId}`

## Error Handling

The script includes comprehensive error handling for:
- Invalid authentication credentials
- Missing projects or users
- Network connectivity issues
- API rate limiting
- Permission conflicts
- Invalid configuration

## Security Considerations

- **PAT Security**: Store Personal Access Tokens securely and never commit them to version control
- **Minimum Permissions**: Use PATs with only the required scopes
- **Token Rotation**: Regularly rotate Personal Access Tokens
- **Audit Logging**: The script logs all operations for audit purposes

## Troubleshooting

### Common Issues

1. **Authentication Errors**
   - Verify PAT is valid and not expired
   - Ensure PAT has required scopes
   - Check organization name is correct

2. **Project Not Found**
   - Verify project name/ID is correct
   - Ensure you have access to the project
   - Check if project exists in the organization

3. **User Not Found**
   - Verify user email address is correct
   - Ensure user exists in the Azure DevOps organization
   - Check if user has been invited to the organization

4. **Permission Errors**
   - Verify PAT has security management permissions
   - Check if you have admin rights on the project
   - Ensure the Contributors group exists

### Debug Mode

Run with verbose logging to see detailed API interactions:

```bash
python azure_devops_repo_manager.py --config config.json --verbose
```

## Limitations

- Requires appropriate permissions in Azure DevOps
- Only works with Azure DevOps Services (cloud), not Azure DevOps Server (on-premises)
- User must already exist in the Azure DevOps organization
- Project must already exist

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This script is provided as-is for educational and automation purposes. Use at your own risk and ensure compliance with your organization's policies.
