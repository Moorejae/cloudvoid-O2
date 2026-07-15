import os
import sys
import subprocess
import requests
import google.generativeai as genai
from datetime import datetime, timedelta

def get_recent_commits():
    # Get commits from the last 24 hours
    since_time = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%dT%H:%M:%S')
    result = subprocess.run(
        ['git', 'log', f'--since="{since_time}"', '--pretty=format:%s%n%b%n---'],
        capture_output=True, text=True
    )
    return result.stdout.strip()

def generate_post(commits, api_key):
    genai.configure(api_key=api_key)
    
    prompt = f"""
You are an expert engineer building an app named CloudVoid in public. Write a daily LinkedIn update based on today's git commits.

CRITICAL RULES FOR YOUR WRITING STYLE:
1. Focus on the journey and the "why". Do not reveal confidential product ideas, raw code, or sensitive data.
2. DO NOT use markdown symbols like *, #, $, or __ in the text.
3. Avoid over-spacing or excessive line breaks. The write-up should flow naturally like human prose.
4. Do not make it sound like unrefined AI work. Be authentic, humble, and technical but accessible.

Today's commits:
{commits}
"""
    model = genai.GenerativeModel('gemini-1.5-flash')
    response = model.generate_content(prompt)
    content = response.text.strip()
    
    # Post-generation cleanup to ensure strict compliance with user's formatting rules
    for char in ['*', '#', '$', '__']:
        content = content.replace(char, '')
    
    return content.strip()

def post_to_linkedin(content, token, person_urn):
    url = 'https://api.linkedin.com/v2/ugcPosts'
    headers = {
        'Authorization': f'Bearer {token}',
        'X-Restli-Protocol-Version': '2.0.0',
        'Content-Type': 'application/json'
    }
    
    payload = {
        "author": f"urn:li:person:{person_urn}",
        "lifecycleState": "PUBLISHED",
        "specificContent": {
            "com.linkedin.ugc.ShareContent": {
                "shareCommentary": {
                    "text": content
                },
                "shareMediaCategory": "NONE"
            }
        },
        "visibility": {
            "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
        }
    }
    
    response = requests.post(url, headers=headers, json=payload)
    if response.status_code == 201:
        print("Successfully posted to LinkedIn!")
    else:
        print(f"Failed to post. Status: {response.status_code}")
        print(response.text)
        sys.exit(1)

def main():
    gemini_key = os.environ.get('GEMINI_API_KEY')
    linkedin_token = os.environ.get('LINKEDIN_ACCESS_TOKEN')
    person_urn = os.environ.get('LINKEDIN_PERSON_URN')
    
    if not all([gemini_key, linkedin_token, person_urn]):
        print("Missing required environment variables (secrets).")
        sys.exit(1)
        
    commits = get_recent_commits()
    if not commits:
        print("No commits found in the last 24 hours. Skipping post.")
        return
        
    print("Generating post from commits...")
    post_content = generate_post(commits, gemini_key)
    print("--- POST CONTENT ---")
    print(post_content)
    print("--------------------")
        
    print("Posting to LinkedIn...")
    post_to_linkedin(post_content, linkedin_token, person_urn)

if __name__ == "__main__":
    main()
