# CLAUDE.md - AI Assistant Guide

This document serves as a comprehensive guide for AI assistants (like Claude) working with this codebase. It contains essential information about the project structure, development workflows, conventions, and best practices.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Repository Structure](#repository-structure)
3. [Development Environment](#development-environment)
4. [Development Workflows](#development-workflows)
5. [Coding Conventions](#coding-conventions)
6. [Testing Guidelines](#testing-guidelines)
7. [Git Workflow](#git-workflow)
8. [Common Tasks](#common-tasks)
9. [Troubleshooting](#troubleshooting)
10. [AI Assistant Guidelines](#ai-assistant-guidelines)

---

## Project Overview

**Repository:** Jzwangyuehan/claudecode
**Current Status:** Initial setup phase

### Purpose

[To be filled: Describe the main purpose and goals of this project]

### Key Technologies

[To be filled: List the main technologies, frameworks, and languages used]

- Language: [e.g., JavaScript, TypeScript, Python, Go, etc.]
- Framework: [e.g., React, Vue, Express, Django, etc.]
- Build Tools: [e.g., Webpack, Vite, npm, yarn, etc.]
- Testing: [e.g., Jest, Pytest, Mocha, etc.]

### Architecture Overview

[To be filled: High-level architecture description]

---

## Repository Structure

```
claudecode/
├── src/                  # [To be created] Source code directory
├── test/                 # [To be created] Test files
├── docs/                 # [To be created] Documentation
├── config/               # [To be created] Configuration files
├── scripts/              # [To be created] Build and utility scripts
├── .github/              # [To be created] GitHub workflows and templates
├── package.json          # [To be created] Project dependencies and scripts
├── README.md             # [To be created] Project README
└── CLAUDE.md             # This file - AI assistant guide
```

**Key Directories:**

- **src/**: [Describe main source directory structure]
- **test/**: [Describe test organization]
- **docs/**: [Describe documentation structure]

---

## Development Environment

### Prerequisites

[To be filled based on project needs]

- Node.js: [version]
- Package Manager: [npm/yarn/pnpm]
- Other tools: [list any other required tools]

### Setup Instructions

```bash
# Clone the repository
git clone [repository-url]
cd claudecode

# Install dependencies
[package-manager] install

# Set up environment variables
cp .env.example .env
# Edit .env with your configuration

# Run development server
[package-manager] run dev
```

### Environment Variables

[To be filled: Document required environment variables]

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| [NAME]   | [Purpose]   | Yes/No   | [Value] |

---

## Development Workflows

### Starting Development

1. Ensure you're on the correct branch
2. Pull latest changes: `git fetch origin && git pull origin [branch]`
3. Install/update dependencies if needed
4. Start development server

### Adding New Features

1. Create a new branch: `git checkout -b claude/feature-name-[session-id]`
2. Implement the feature following coding conventions
3. Write tests for new functionality
4. Run tests and linting
5. Commit changes with descriptive messages
6. Push to remote and create pull request

### Code Review Process

[To be filled: Describe code review expectations]

---

## Coding Conventions

### General Principles

- **Clarity over cleverness**: Write clear, readable code
- **Consistency**: Follow existing patterns in the codebase
- **Documentation**: Comment complex logic, document public APIs
- **Error handling**: Always handle errors appropriately
- **Security**: Follow security best practices, avoid vulnerabilities

### Code Style

[To be filled based on project language/framework]

**File Naming:**
- [Convention for file names]

**Variable Naming:**
- Use descriptive names
- [camelCase/snake_case/PascalCase conventions]

**Function/Method Naming:**
- Use verb-based names for functions
- [Naming conventions]

**Comments:**
- Use JSDoc/docstring style for function documentation
- Explain "why" not "what" in inline comments

### Common Patterns

[To be filled with project-specific patterns]

**Example:**
```javascript
// Pattern for async error handling
try {
  const result = await someAsyncOperation();
  return result;
} catch (error) {
  logger.error('Operation failed:', error);
  throw new CustomError('User-friendly message', error);
}
```

---

## Testing Guidelines

### Test Structure

[To be filled: Describe test organization]

### Running Tests

```bash
# Run all tests
[command]

# Run specific test file
[command]

# Run with coverage
[command]

# Run in watch mode
[command]
```

### Writing Tests

- **Unit Tests**: Test individual functions/methods in isolation
- **Integration Tests**: Test interactions between components
- **E2E Tests**: Test complete user workflows

**Test Naming Convention:**
```javascript
describe('[Component/Function Name]', () => {
  it('should [expected behavior] when [condition]', () => {
    // Test implementation
  });
});
```

### Test Coverage

- Aim for [X]% code coverage
- All new features must include tests
- Critical paths must have 100% coverage

---

## Git Workflow

### Branch Naming

**Convention:** `claude/[feature-description]-[session-id]`

Example: `claude/add-user-auth-01CN3dnm5ux9q7vxHoBGSLG4`

### Commit Messages

Follow the conventional commits specification:

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types:**
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting, etc.)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

**Example:**
```
feat(auth): add JWT token validation

Implement JWT token validation middleware for API routes.
Includes token expiration checking and signature verification.

Closes #123
```

### Pushing Changes

```bash
# Always push to the designated branch with -u flag
git push -u origin claude/[branch-name]

# If push fails due to network errors, it will retry automatically
```

### Pull Requests

1. Ensure all tests pass
2. Update documentation if needed
3. Write clear PR description explaining:
   - What changes were made
   - Why the changes were needed
   - How to test the changes
4. Link related issues

---

## Common Tasks

### Adding a Dependency

```bash
[package-manager] install [package-name]

# For dev dependencies
[package-manager] install -D [package-name]
```

### Building for Production

```bash
[build command]
```

### Linting and Formatting

```bash
# Run linter
[lint command]

# Fix auto-fixable issues
[lint fix command]

# Format code
[format command]
```

### Database Operations

[To be filled if applicable]

```bash
# Run migrations
[command]

# Seed database
[command]

# Reset database
[command]
```

---

## Troubleshooting

### Common Issues

#### Issue: [Common Problem]

**Symptoms:**
- [What you'll see]

**Solution:**
```bash
[How to fix it]
```

#### Issue: Dependencies out of sync

**Symptoms:**
- Build failures after pulling changes
- Module not found errors

**Solution:**
```bash
rm -rf node_modules
[package-manager] install
```

### Debug Mode

[How to enable debug logging and troubleshoot]

---

## AI Assistant Guidelines

### Best Practices for AI Assistants

1. **Always Read Before Write**
   - Use Read tool before editing existing files
   - Understand context before making changes

2. **Use TodoWrite for Complex Tasks**
   - Break down multi-step tasks
   - Track progress transparently
   - Update status as work progresses

3. **Follow Security Best Practices**
   - Never commit secrets or credentials
   - Validate and sanitize user inputs
   - Avoid SQL injection, XSS, and other OWASP vulnerabilities
   - Review code for security issues before committing

4. **Test Before Committing**
   - Run tests to ensure nothing breaks
   - Fix any failing tests
   - Add tests for new functionality

5. **Clear Communication**
   - Explain what you're doing and why
   - Reference specific files and line numbers
   - Ask for clarification when requirements are ambiguous

6. **Respect Conventions**
   - Follow existing code style
   - Use established patterns
   - Don't introduce new patterns without discussion

### Tool Usage Priorities

1. **For File Search**: Use Task tool with Explore agent for broad searches
2. **For Reading Files**: Use Read tool directly
3. **For Code Changes**: Use Edit tool for existing files, avoid creating new files unless necessary
4. **For Git Operations**: Use Bash tool with proper retry logic

### Code Quality Checklist

Before committing, verify:

- [ ] Code follows project conventions
- [ ] All tests pass
- [ ] No security vulnerabilities introduced
- [ ] Error handling is appropriate
- [ ] Code is documented where needed
- [ ] No debugging code or console.logs left in
- [ ] Dependencies are properly declared
- [ ] No secrets or credentials in code

### Common Mistakes to Avoid

1. **Don't** create new files when editing existing ones would suffice
2. **Don't** commit without running tests first
3. **Don't** use placeholders in tool calls - wait for actual values
4. **Don't** skip reading files before editing them
5. **Don't** make assumptions - ask when unclear
6. **Don't** batch todo completions - update as you go
7. **Don't** use bash for file operations when specialized tools exist

### File Reference Format

When referencing code, use the format: `file_path:line_number`

Example: "The authentication logic is in `src/auth/login.ts:45`"

---

## Project-Specific Notes

[To be filled: Add any project-specific quirks, gotchas, or important notes]

### Known Issues

[List any known issues or limitations]

### Future Enhancements

[List planned improvements or features]

---

## Updating This Document

This document should be updated whenever:

- Project structure changes significantly
- New conventions are established
- New tools or workflows are adopted
- Common issues are discovered

**Last Updated:** [Date will be updated automatically]
**Last Updated By:** [AI Assistant or Human]

---

## Resources

### Documentation Links

- [Project Documentation]: [URL]
- [API Documentation]: [URL]
- [Contributing Guidelines]: [URL]

### External Resources

- [Relevant framework docs]
- [Tool documentation]
- [Style guides]

---

## Notes for Future AI Assistants

When you first work with this codebase:

1. Read this entire document thoroughly
2. Explore the actual file structure (it may have evolved)
3. Check recent commits to understand current development focus
4. Review open issues and pull requests for context
5. Update this document if you find it's outdated
6. Ask clarifying questions when the documentation is unclear

Remember: This document is a living guide. Keep it updated and accurate so it remains useful for future AI assistants and human developers.
