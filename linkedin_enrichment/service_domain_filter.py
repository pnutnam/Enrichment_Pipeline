#!/usr/bin/env python3
"""
Comprehensive list of service/spam email domains to filter out.
These are subscription services, platforms, and automated emails - not real customers.
"""

# Service/Platform Email Domains to Exclude
SERVICE_DOMAINS = {
    # Email/Communication Platforms
    'gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com', 'aol.com',
    'icloud.com', 'mail.com', 'protonmail.com', 'googlemail.com',
    
    # Social Media & Professional Networks
    'google.com', 'linkedin.com', 'facebook.com', 'instagram.com',
    'twitter.com', 'x.com', 'threads.net', 'tiktok.com',
    
    # Project Management & Collaboration
    'asana.com', 'monday.com', 'clickup.com', 'notion.so',
    'miro.com', 'figma.com', 'canva.com', 'trello.com',
    'slack.com', 'discord.com', 'zoom.us', 'teams.microsoft.com',
    
    # E-commerce & Payments
    'shopify.com', 'amazon.com', 'amazon.co.uk', 'ebay.com',
    'stripe.com', 'paypal.com', 'square.com', 'squareup.com',
    'klarna.com', 'gocardless.com',
    
    # Freelance & Job Platforms
    'upwork.com', 'fiverr.com', 'freelancer.com', 'toptal.com',
    
    # Marketing & Email Services
    'mailchimp.com', 'sendgrid.com', 'constantcontact.com',
    'hubspot.com', 'activecampaign.com', 'convertkit.com',
    'beehiiv.com', 'substack.com', 'ghost.org',
    'benchmarkemail.com', 'kajabi.com', 'kajabimail.net',
    
    # Design & Creative Platforms
    'dribbble.com', 'behance.com', 'adobe.com', 'adobecom',
    'canva.com', 'figma.com',
    
    # Learning & Course Platforms
    'skillshare.com', 'skillsharcom', 'udemy.com', 'coursera.org',
    'teachable.com', 'thinkific.com',
    
    # Finance & Banking
    'chase.com', 'mcmap.chase', 'starlingbank.com', 'monzo.com',
    'revolut.com', 'wise.com', 'intuit.com', 'quickbooks.com',
    'turbotax.com',
    
    # Cloud Storage & File Sharing
    'dropbox.com', 'box.com', 'onedrive.com', 'drive.google.com',
    
    # CRM & Sales Tools
    'salesforce.com', 'hubspot.com', 'pipedrive.com',
    'attio.com', 'copper.com',
    
    # Productivity & Note-taking
    'evernote.com', 'onenote.com', 'notion.so', 'roam.com',
    'obsidian.md', 'craft.do',
    
    # Video & Media
    'youtube.com', 'vimeo.com', 'loom.com', 'descript.com',
    'audible.com', 'audiblco.uk', 'audible.co.uk',
    'spotify.com', 'soundcloud.com',
    
    # Reading & Publishing
    'medium.com', 'substack.com', 'ghost.org', 'wordpress.com',
    'wix.com', 'squarespace.com', 'everand.com',
    
    # Analytics & Tracking
    'google-analytics.com', 'mixpanel.com', 'amplitude.com',
    'segment.com', 'heap.io',
    
    # Developer Tools
    'github.com', 'gitlab.com', 'bitbucket.org',
    'heroku.com', 'netlify.com', 'vercel.com',
    
    # Stock & Printing Services
    'printful.com', 'printify.com', 'vistaprint.com',
    'moo.com', 'printedeasy.com',
    
    # Misc Services
    'trustpilot.com', 'trustpilotcom', 'trustpilotmail.com',
    'facilitator.com', 'circle.so', 'notification.circle.so',
    'glideapps.com', 'airtable.com', 'zapier.com',
    'ifttt.com', 'make.com', 'integromat.com',
    'honeybook.com', 'dubsado.com', 'bonsai.io',
    'read.ai', 'otter.ai', 'fireflies.ai',
    'neuronwriter.com', 'jasper.ai', 'copy.ai',
    'grammarly.com', 'hemingwayapp.com',
    'termly.io', 'iubenda.com',
    'atlassian.com', 'atlassian.net',
    'bni.com', 'meetup.com', 'eventbrite.com',
    
    # Partial domain matches (will be checked with 'in' operator)
    'mail.', 'email.', 'e.', 'noreply', 'no-reply',
    'donotreply', 'do-not-reply', 'notifications',
    'updates.', 'news.', 'newsletter.', 'marketing.',
    'mktg.', 'mg.', 'messaging.', 'accounts.',
    'auto-confirm', 'shipment-tracking', 'account-update',
    'room_', 'team@', 'hello@', 'support@', 'info@'
}

def is_service_domain(email):
    """
    Check if an email address is from a service/spam domain.
    Returns True if it should be filtered out.
    """
    if not email or '@' not in email:
        return True
    
    domain = email.split('@')[1].lower()
    
    # Direct match
    if domain in SERVICE_DOMAINS:
        return True
    
    # Partial match for subdomains
    for service in SERVICE_DOMAINS:
        if service.startswith(('mail.', 'email.', 'e.', 'updates.', 'news.')):
            if domain.endswith(service) or service in domain:
                return True
    
    # Check for common service patterns
    service_patterns = [
        'mail.', 'email.', 'e.', 'noreply', 'no-reply',
        'donotreply', 'notifications', 'updates.',
        'news.', 'newsletter.', 'marketing.', 'mktg.',
        'mg.', 'messaging.', 'accounts.', 'hello.',
        'support.', 'info.', 'team.', 'auto-confirm'
    ]
    
    for pattern in service_patterns:
        if pattern in domain:
            return True
    
    return False

if __name__ == "__main__":
    # Test cases
    test_emails = [
        "john@company.com",  # Should pass
        "team@mail.clickup.com",  # Should filter
        "hello@shopify.com",  # Should filter
        "user@gmail.com",  # Should filter
        "noreply@linkedin.com",  # Should filter
        "contact@realcompany.co.uk",  # Should pass
    ]
    
    for email in test_emails:
        result = "FILTER" if is_service_domain(email) else "KEEP"
        print(f"{result}: {email}")
