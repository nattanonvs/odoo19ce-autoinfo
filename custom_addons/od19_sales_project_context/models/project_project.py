from odoo import api, models


class ProjectProject(models.Model):
    _inherit = "project.project"

    # Let the Customer Project drop-down on the sale order be searched by
    # Job Number as well as by project name.
    _rec_names_search = ["name", "job_no"]

    @api.model
    @api.readonly
    def name_search(self, name="", domain=None, operator="ilike", limit=100):
        """Present projects as ``[JOB-NO] Name`` in relational drop-downs.

        The base implementation already searches the ``_rec_names_search``
        fields (name + job_no); this override only enriches the returned
        labels so users can see and search the Job Number from the Customer
        Project field, without changing the global ``display_name``.
        """
        results = super().name_search(
            name=name, domain=domain, operator=operator, limit=limit
        )
        if not results:
            return results
        projects = self.browse([res_id for res_id, _label in results])
        labels = {
            project.id: "[%s] %s" % (project.job_no, project.name)
            for project in projects
            if project.job_no
        }
        return [(res_id, labels.get(res_id, label)) for res_id, label in results]
