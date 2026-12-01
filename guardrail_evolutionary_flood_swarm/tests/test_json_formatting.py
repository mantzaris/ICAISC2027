"""Decoder formatting restriction must preserve whitespace inside string data."""
import json
import unittest


class JsonFormattingTests(unittest.TestCase):
    def test_installed_decoder_restricts_formatting_but_preserves_string_content(self):
        try:import xgrammar as xgr
        except ImportError:self.skipTest('run project .venv for installed xgrammar check')
        schema={'type':'object','properties':{'text':{'type':'string'}},
                'required':['text'],'additionalProperties':False}
        compiler=xgr.GrammarCompiler(xgr.TokenizerInfo([chr(i) for i in range(128)],stop_token_ids=[0]),max_threads=1)
        restricted=compiler.compile_json_schema(schema,any_whitespace=False)
        flexible=compiler.compile_json_schema(schema,any_whitespace=True)
        value={'text':'two  words\tand a newline\nremain data'}
        normal=json.dumps(value)
        extra='{ \n   '+normal[1:-1]+'    \n}'
        def accepts(compiled,text):
            matcher=xgr.GrammarMatcher(compiled,terminate_without_stop_token=True)
            return matcher.accept_string(text) and matcher.is_terminated()
        self.assertTrue(accepts(restricted,normal))
        self.assertTrue(accepts(flexible,extra))
        self.assertFalse(accepts(restricted,extra))
        self.assertEqual(json.loads(normal),value)
        self.assertEqual(json.loads(extra),value)


if __name__=='__main__':unittest.main()
