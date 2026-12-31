from calibre.customize import InterfaceActionBase


class AllLibrariesSearch(InterfaceActionBase):
    name                    = 'All Libraries Search'
    description             = 'Search every calibre library at once, without building an index'
    supported_platforms     = ['windows', 'osx', 'linux']
    author                  = 'Dunhill'
    version                 = (1, 6, 0)
    minimum_calibre_version = (6, 0, 0)
    actual_plugin           = 'calibre_plugins.all_libraries_search.ui:SearchAction'

    def is_customizable(self):
        return True

    def config_widget(self):
        from calibre_plugins.all_libraries_search.config import ConfigWidget
        return ConfigWidget()

    def save_settings(self, config_widget):
        config_widget.save_settings()
        action = getattr(self, 'actual_plugin_', None)
        if action is not None:
            action.settings_changed()
