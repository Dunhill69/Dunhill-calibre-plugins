from calibre.customize import InterfaceActionBase


class AllLibrariesSearch(InterfaceActionBase):
    name                    = 'All Libraries Search'
    description             = 'Search every calibre library at once, without building an index'
    supported_platforms     = ['windows', 'osx', 'linux']
    author                  = 'Dunhill'
    version                 = (1, 4, 1)
    minimum_calibre_version = (6, 0, 0)
    actual_plugin           = 'calibre_plugins.all_libraries_search.ui:SearchAction'
