#!/usr/bin/env python
# -*- coding: utf-8 -*-

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

try:
    load_translations()
except NameError:
    pass

from calibre.customize import InterfaceActionBase


class CoverStylesBase(InterfaceActionBase):
    name = 'Cover Styles'
    description = (_('Generates covers in many book-design styles, or from your own templates, and '
                     'assigns them to the selected books.'))
    supported_platforms = ['windows', 'osx', 'linux']
    author = 'Dunhill'
    version = (1, 0, 0)
    minimum_calibre_version = (6, 0, 0)

    actual_plugin = 'calibre_plugins.cover_styles.ui:CoverStylesAction'

    def is_customizable(self):
        return False
