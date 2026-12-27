"""Mock-only registry adapter tests. No driver or database access."""
import unittest
from unittest.mock import MagicMock
from theatre_ai.registry_reader import RegistryReader, RegistryUnavailable, ROLE

def fixture():
    env = {"THEATRE_REGISTRY_ENABLED":"1","VERCEL_ENV":"preview",
           "THEATRE_REGISTRY_PROJECT_REF":"abcdefghijklmnopqrst",
           "THEATRE_REGISTRY_HOST":"db.abcdefghijklmnopqrst.supabase.co",
           "THEATRE_REGISTRY_PASSWORD":"test-only-not-a-real-credential",
           "THEATRE_REGISTRY_CA_FILE":"/not-used/test-ca.pem"}
    connect = MagicMock()
    cur = connect.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
    cur.fetchone.return_value = (ROLE, ROLE)
    cur.fetchmany.return_value = [("theatre-audio-ai","Example","active")]
    return env,connect,cur

class RegistryTests(unittest.TestCase):
    def test_disabled_missing_and_nonpreview(self):
        for replacement in ({"THEATRE_REGISTRY_ENABLED":"0"},{"VERCEL_ENV":"production"},
                            {"THEATRE_REGISTRY_PASSWORD":""},{"THEATRE_REGISTRY_CA_FILE":""},
                            {"THEATRE_REGISTRY_HOST":"example.invalid"}):
            env,connect,cur=fixture()
            env.update(replacement)
            with self.assertRaises(RegistryUnavailable):
                RegistryReader(env,connect).health()
            connect.assert_not_called()

    def test_narrow_methods_and_parameters(self):
        env,connect,cur=fixture()
        reader=RegistryReader(env,connect)
        for method in (reader.projects,reader.workstreams,reader.connectors,reader.models,
                       reader.datasets,reader.training_runs,reader.evaluation_runs,reader.research):
            self.assertEqual(len(method(1)),1)
            query,params=cur.execute.call_args.args
            self.assertTrue(query.startswith("SELECT "))
            self.assertNotIn("SELECT *",query)
            self.assertEqual(params,("theatre-audio-ai",1))
        self.assertTrue(reader.health())
        settings=connect.call_args.kwargs
        self.assertEqual(settings["user"],ROLE)
        self.assertEqual(settings["sslmode"],"verify-full")
        self.assertEqual(settings["connect_timeout"],4)
        self.assertIn(unittest.mock.call("SET TRANSACTION READ ONLY"),cur.execute.call_args_list)
        self.assertIn(unittest.mock.call("SET LOCAL statement_timeout = '2000ms'"),cur.execute.call_args_list)

    def test_invalid_limits_no_connection(self):
        for value in (0,51,True,"1",None):
            env,connect,_=fixture()
            with self.assertRaises(RegistryUnavailable):
                RegistryReader(env,connect).projects(value)
            connect.assert_not_called()

    def test_wrong_role_and_overflow_hold(self):
        for rows,identity in (([("x",)],("postgres","postgres")),([("x",),("y",)],(ROLE,ROLE))):
            env,connect,cur=fixture()
            cur.fetchone.return_value=identity
            cur.fetchmany.return_value=rows
            with self.assertRaises(RegistryUnavailable):
                RegistryReader(env,connect).projects(1)

    def test_connection_and_query_failure_no_secret_logging(self):
        for stage in ("connect","query"):
            env,connect,cur=fixture()
            marker=env["THEATRE_REGISTRY_PASSWORD"]
            if stage=="connect": connect.side_effect=RuntimeError(marker)
            else: cur.execute.side_effect=RuntimeError(marker)
            with self.assertLogs("theatre_ai.registry_reader",level="WARNING") as log:
                with self.assertRaises(RegistryUnavailable) as error:
                    RegistryReader(env,connect).health()
            self.assertNotIn(marker,str(error.exception))
            self.assertNotIn(marker," ".join(log.output))
            self.assertIsNone(error.exception.__cause__)
