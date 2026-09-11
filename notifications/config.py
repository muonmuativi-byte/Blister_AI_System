"""SMTP configuration is opt-in and fails closed without exposing input values."""
from dataclasses import dataclass, field
from email.headerregistry import Address
from email.errors import HeaderParseError
import math
import os


@dataclass(frozen=True)
class EmailConfig:
    state: str = 'DISABLED'
    reason: str = 'NOT_ENABLED'
    host: str = field(default='',repr=False)
    port: int = 587
    username: str = field(default='',repr=False)
    password: str = field(default='',repr=False)
    sender: str = field(default='',repr=False)
    recipients: tuple = field(default=(),repr=False)
    use_tls: bool = True
    use_ssl: bool = False
    timeout: float = 10
    poll_seconds: float = 2
    severities: tuple = ('CRITICAL',)

    def public_status(self):
        return {'state':self.state,'reason':self.reason,'policy':'NEW_RAISED_ONLY_NO_REPLAY',
                'severities':list(self.severities),'smtp_attempts_per_alarm':1}


def boolean(value):
    if value.lower() not in ('true','false','1','0'):raise ValueError('Invalid boolean')
    return value.lower() in ('true','1')


def mailbox(value):
    if not value or not value.isascii() or any(c in value for c in '\r\n'):raise ValueError('Invalid address')
    parsed=Address(addr_spec=value)
    if not parsed.username or not parsed.domain:raise ValueError('Invalid address')
    return parsed.addr_spec


def load_config(env=None):
    if env is None:
        from core import settings  # Existing .env loader; no values are printed.
        env=os.environ
    try:
        if not boolean(env.get('BLISTER_EMAIL_ENABLED','false')):return EmailConfig()
        host=env.get('SMTP_HOST','').strip();sender=env.get('SMTP_FROM','').strip();to=env.get('SMTP_TO','').strip()
        if not all((host,sender,to)):return EmailConfig(state='UNAVAILABLE',reason='MISSING_SMTP_CONFIG')
        if any(c.isspace() for c in host) or '://' in host or '@' in host:raise ValueError('Invalid host')
        port=int(env.get('SMTP_PORT','587'));timeout=float(env.get('SMTP_TIMEOUT_SECONDS','10'))
        poll=float(env.get('BLISTER_EMAIL_POLL_SECONDS','2'))
        if not 1<=port<=65535 or not math.isfinite(timeout) or not 1<=timeout<=30 or not math.isfinite(poll) or not 1<=poll<=60:raise ValueError('Invalid range')
        tls=boolean(env.get('SMTP_USE_TLS','true'));ssl=boolean(env.get('SMTP_USE_SSL','false'))
        if tls and ssl:raise ValueError('Select one TLS mode')
        if not (tls or ssl) and host not in ('localhost','127.0.0.1','::1'):raise ValueError('TLS required outside loopback')
        username=env.get('SMTP_USERNAME','');password=env.get('SMTP_PASSWORD','')
        if bool(username)!=bool(password):raise ValueError('Incomplete credentials')
        recipients=tuple(dict.fromkeys(mailbox(value.strip()) for value in to.split(',')))
        if not 1<=len(recipients)<=10:raise ValueError('Recipient limit')
        severities=tuple(dict.fromkeys(v.strip().upper() for v in env.get('BLISTER_EMAIL_SEVERITIES','CRITICAL').split(',')))
        if not severities or any(v not in ('CRITICAL','WARNING') for v in severities):raise ValueError('Invalid severity')
        return EmailConfig('ENABLED','CONFIGURED',host,port,username,password,mailbox(sender),recipients,tls,ssl,timeout,poll,severities)
    except (ValueError,TypeError,IndexError,HeaderParseError):
        return EmailConfig(state='UNAVAILABLE',reason='INVALID_SMTP_CONFIG')
