# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is the **CAE-LLM Development Lifecycle Enhancement Suite** - an intelligent assistant toolkit that integrates with SVN version control and Jenkins CI/CD pipeline to enhance CAE software development workflows using Large Language Models.

## Architecture

The system consists of four core components designed for enterprise internal networks:

1. **LLM Inference Service** - Standalone API service providing text generation capabilities
2. **Jenkins Analyzer Module** - Automated code analysis and reporting triggered by SVN commits
3. **SVN Commit Helper** - Local client tool for intelligent commit message generation
4. **Release Notes Generator** - Jenkins job for automated release documentation

## Key System Requirements

- **Environment**: Enterprise internal network only (offline deployment)
- **Version Control**: SVN with post-commit hooks
- **CI/CD**: Jenkins 2.x+ with Subversion Plugin and Email Extension Plugin
- **LLM Service**: Python 3.8+, PyTorch, FastAPI
- **Client**: Cross-platform support (Windows, Linux, macOS) with SVN CLI

## Core Workflows

### Code Review Process
1. Developer commits to SVN
2. Post-commit hook triggers Jenkins job
3. Jenkins extracts diff using `svn diff -c [Revision]`
4. LLM analyzes code changes and generates review
5. Impact analysis for critical files using `svnlook changed -r [Revision]`
6. HTML-formatted email sent to developer and team

### Smart Commit Messages
1. Developer runs local client script
2. Script executes `svn diff` to get local changes
3. LLM generates Conventional Commits compliant message
4. Interactive terminal prompts: [A]ccept, [E]dit, [C]ancel

### Release Notes Generation
1. Jenkins job triggered with start/end revision range
2. Extract commit logs using `svn log -r [Start_Rev]:[End_Rev] --verbose`
3. LLM categorizes and summarizes changes
4. Generate structured Markdown file as build artifact

## Performance Requirements

- **Commit Helper**: < 15 seconds end-to-end
- **CI Analysis**: < 5 minutes from commit to email notification
- **LLM API**: < 5 seconds response time

## Security & Configuration

- All services run on internal network only
- Configuration externalized in YAML files (API endpoints, email lists, critical file patterns, prompts)
- Credentials managed through Jenkins Credentials
- No hardcoded sensitive information