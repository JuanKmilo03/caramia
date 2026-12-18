FROM odoo:18.0

COPY ./custom_addons /mnt/extra-addons/
COPY --chmod=755 entrypoint.sh /entrypoint.sh
COPY scripts/configure_odoo.py /usr/local/bin/configure_odoo.py
COPY config/odoo.conf /etc/odoo/odoo.conf.template
COPY --chown=odoo:odoo --chmod=600 config/odoo.conf /etc/odoo/odoo.conf
ENTRYPOINT ["/entrypoint.sh"]
CMD ["odoo", "-c", "/etc/odoo/odoo.conf"]
