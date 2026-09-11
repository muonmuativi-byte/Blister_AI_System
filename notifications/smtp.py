"""One bounded SMTP attempt, called only by the independent notification process."""
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import format_datetime
import logging
import smtplib
import ssl
from uuid import UUID

log=logging.getLogger('blister.email')
SYSTEM_NAME='BLISTER PACK INSPECTION & SORTING SCADA SYSTEM'


def alarm_message(config,alarm,*,test=False):
    source=alarm.get('source') if alarm.get('source') in ('SIMULATION','REAL') else 'UNKNOWN'
    severity=alarm.get('severity') if alarm.get('severity') in ('CRITICAL','WARNING') else 'UNKNOWN'
    code=' '.join(str(alarm.get('code','UNKNOWN')).split())[:100]
    instance=str(UUID(str(alarm['alarm_instance_id'])))
    when=alarm.get('raised_at')
    raised=when.astimezone(timezone.utc).isoformat() if isinstance(when,datetime) and when.utcoffset() is not None else 'UNKNOWN'
    message=EmailMessage();message['From']=config.sender;message['To']=', '.join(config.recipients)
    message['Subject']=f'[{source}{"/TEST" if test else ""}] Blister alarm RAISED — {severity} {code}'
    message['Date']=format_datetime(datetime.now(timezone.utc))
    message['Message-ID']=f'<blister-raised-{instance}@{config.sender.split("@")[-1]}>'
    message.set_content('\n'.join([SYSTEM_NAME,'SOURCE: '+source,'TEST NOTIFICATION — no machine condition asserted.' if test else 'Notification of a recorded RAISED transition, not current live status.',
        'Severity: '+severity,'Alarm: '+code,'Message: '+str(alarm.get('description') or '—')[:2000],
        'Raised time (UTC): '+raised,'Alarm instance: '+instance,'Machine run: '+str(alarm.get('machine_run_id') or '—'),
        'SIMULATION data is not a verified real-machine condition.' if source=='SIMULATION' else '',
        'Check SCADA for current condition. ACK and CLEAR are separate.']))
    return message


def send_alarm(config,alarm,*,test=False):
    if config.state!='ENABLED':return config.state
    try:
        message=alarm_message(config,alarm,test=test)
        context=ssl.create_default_context()
        factory=smtplib.SMTP_SSL if config.use_ssl else smtplib.SMTP
        options={'host':config.host,'port':config.port,'timeout':config.timeout,'local_hostname':'blister-scada.local'}
        if config.use_ssl:options['context']=context
        with factory(**options) as client:
            client.ehlo()
            if config.use_tls:client.starttls(context=context);client.ehlo()
            if config.username:client.login(config.username,config.password)
            refused=client.send_message(message,from_addr=config.sender,to_addrs=list(config.recipients))
        result='PARTIAL_REFUSAL' if refused else 'SMTP_ACCEPTED'
    except TimeoutError:result='TIMEOUT'
    except smtplib.SMTPAuthenticationError:result='AUTH_FAILED'
    except smtplib.SMTPException:result='SMTP_FAILED'
    except OSError:result='NETWORK_ERROR'
    except Exception:result='NOTIFICATION_ERROR'
    # No SMTP exception/reply/config/body in logs: providers may echo sensitive values.
    log.log(logging.INFO if result=='SMTP_ACCEPTED' else logging.WARNING,'Email result=%s; attempts=1; no automatic retry',result)
    return result
