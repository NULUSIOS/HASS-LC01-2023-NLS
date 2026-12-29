"""Certificate check for the car's cloud (*.aion.connectedcar.cloud).

These servers use a certificate from Geely's private authority, which no public
trust store knows, and they do not send the authority's own certificate. So
instead of turning the check off, only this exact certificate is trusted, and
only for requests that pass CAR_CLOUD_SSL. Host name and expiry are checked too.

One certificate covers all five hosts. It expires on 28 June 2028. When Geely
replaces it, requests fail with a certificate error until it is updated here:

    openssl s_client -connect vehicle-data-tls.aion.connectedcar.cloud:443 \\
      -servername vehicle-data-tls.aion.connectedcar.cloud </dev/null | openssl x509

Owners can turn the check off in the options, for example to keep going between
such a renewal and the next release. It is on unless they do.
"""

import ssl

from .const import CONFIG_VERIFY_CERTIFICATE, CONFIG_VIN_KEY, DOMAIN

CAR_CLOUD_CERTIFICATE = """\
-----BEGIN CERTIFICATE-----
MIIFrzCCBVWgAwIBAgIRAJdp680u6XifSq2/mXDess4wCgYIKoZIzj0EAwIwgaIx
CzAJBgNVBAYTAkNOMREwDwYDVQQIEwhaaGVqaWFuZzERMA8GA1UEBxMISGFuZ3po
b3UxJjAkBgNVBAoTHUdlZWx5IEF1dG9tb2JpbGUgSG9sZGluZ3MgTHRkMRswGQYD
VQQLExJHZWVseSBUcnVzdCBDZW50ZXIxKDAmBgNVBAMTH0V4dGVybmFsIFNlcnZp
Y2VzIElzc3VpbmcgRVUtQ0EwHhcNMjYwNjI5MDI0NTIzWhcNMjgwNjI4MDI0NTIz
WjCB6zEkMCIGA1UECwwbQ29ubmVjdGVkIENsb3VkIEVuZ2luZWVyaW5nMQ8wDQYD
VQQHDAZTd2VkZW4xEzARBgNVBAgMCkdvdGhlbmJ1cmcxCzAJBgNVBAYTAlNWMTgw
NgYDVQQKDC9FbGVjdHJpY2FsIEFyY2hpdGVjdHVyZSBhbmQgRmVhdHVyZSBkZXZl
bG9wbWVudDEgMB4GA1UEAwwXYWlvbi5jb25uZWN0ZWRjYXIuY2xvdWQxFTATBgoJ
kiaJk/IsZAEZFgVHZWVseTEdMBsGCgmSJomT8ixkARkWDUNvbm5lY3RlZCBDYXIw
WTATBgcqhkjOPQIBBggqhkjOPQMBBwNCAAQQH8wEJ4a4V/NTZM4nlwCrL5/mkF4Y
5QciIRZzlrSQhEXGqmps/zwNB9GmaU61iz+0WyYsAy+RVKb7FBsqJ8Wzo4IDHzCC
AxswHwYDVR0jBBgwFoAUS0bk/ChED6nv+onaNwWkBCTs4TIwHQYDVR0OBBYEFJxa
3cW4NLkL1iCx3hzTTXONylLqMD0GCCsGAQUFBwEBBDEwLzAtBggrBgEFBQcwAYYh
aHR0cDovL3BraS1vY3NwLWV1LmdlZWx5LmNvbToyNTYwMA4GA1UdDwEB/wQEAwID
qDAdBgNVHSUEFjAUBggrBgEFBQcDAQYIKwYBBQUHAwIwggJpBgNVHREEggJgMIIC
XIIyZGlnaXRhbC12ZWhpY2xlLWFjY2Vzcy10bHMuYWlvbi5jb25uZWN0ZWRjYXIu
Y2xvdWSCLmNhcnNoYXJpbmctc2VydmljZS10bHMuYWlvbi5jb25uZWN0ZWRjYXIu
Y2xvdWSCLnZlaGljbGUtbmF2aWdhdGlvbi10bHMuYWlvbi5jb25uZWN0ZWRjYXIu
Y2xvdWSCMHNlcnZpY2UtcHJvdmlzaW9uaW5nLXRscy5haW9uLmNvbm5lY3RlZGNh
ci5jbG91ZIItdmVoaWNsZS1saWZlY3ljbGUtdGxzLmFpb24uY29ubmVjdGVkY2Fy
LmNsb3Vkgip1c2VyLWxpZmVjeWNsZS10bHMuYWlvbi5jb25uZWN0ZWRjYXIuY2xv
dWSCMnJlbW90ZS12ZWhpY2xlLWNvbnRyb2wtdGxzLmFpb24uY29ubmVjdGVkY2Fy
LmNsb3Vkgih2ZWhpY2xlLWRhdGEtdGxzLmFpb24uY29ubmVjdGVkY2FyLmNsb3Vk
gi1wZXJzb25hbC1zZXR0aW5ncy10bHMuYWlvbi5jb25uZWN0ZWRjYXIuY2xvdWSC
LGRlbGVnYXRlZC1kcml2ZXItdGxzLmFpb24uY29ubmVjdGVkY2FyLmNsb3Vkgi5n
ZW9zcGF0aWFsLWxvY2F0b3ItdGxzLmFpb24uY29ubmVjdGVkY2FyLmNsb3Vkgixp
aHUtdXJsLXByb3ZpZGVyLXRscy5haW9uLmNvbm5lY3RlZGNhci5jbG91ZIIgY2lt
cy10bHMuYWlvbi5jb25uZWN0ZWRjYXIuY2xvdWQwCgYIKoZIzj0EAwIDSAAwRQIg
UjRi0uzlisN4I6TCFAnDDromyayzkDDtQwJkcWSuNI4CIQDySD1aQsLjlQoFhIBm
5KsJsEwMxZB+W+a5onX61HP0Cw==
-----END CERTIFICATE-----
"""


def create_ssl_context(certificate: str) -> ssl.SSLContext:
    """Return a context that trusts only the given server certificate."""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)  # checks certificate and host
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
    context.load_verify_locations(cadata=certificate)
    return context


# Built on import, which Home Assistant does outside the event loop.
CAR_CLOUD_SSL = create_ssl_context(CAR_CLOUD_CERTIFICATE)

CERTIFICATE_CHANGED = (
    "The certificate of the Lynk & Co car servers is not the expected one, so "
    "nothing was sent. It was probably renewed: check for an update of this "
    "integration, or turn the certificate check off in its options until there is one."
)


def car_cloud_ssl(hass, vin) -> ssl.SSLContext | bool:
    """Return the `ssl` argument for a request about this car."""
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.data.get(CONFIG_VIN_KEY) == vin:
            return ssl_argument(entry.options.get(CONFIG_VERIFY_CERTIFICATE, True))
    return CAR_CLOUD_SSL


def ssl_argument(verify: bool) -> ssl.SSLContext | bool:
    """Return the pinned context, or False when the owner turned the check off."""
    return CAR_CLOUD_SSL if verify else False
