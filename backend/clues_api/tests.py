from django.test import TestCase


class CluesApiSmokeTests(TestCase):
	def test_health(self):
		response = self.client.get("/api/health/")
		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.json().get("status"), "ok")

	def test_choices(self):
		response = self.client.get("/api/choices/")
		self.assertEqual(response.status_code, 200)
		data = response.json()
		self.assertIsInstance(data, list)
		self.assertGreater(len(data), 0)

	def test_consulta_requires_clues(self):
		response = self.client.get("/api/consulta/")
		self.assertEqual(response.status_code, 400)

	def test_consulta_nacional(self):
		response = self.client.get("/api/consulta/?clues=NACIONAL")
		self.assertEqual(response.status_code, 200)
		payload = response.json()
		self.assertIn("resumen", payload)
		self.assertIn("historico", payload)
		self.assertIn("personas", payload)

	def test_descargas_nacional(self):
		excel = self.client.get("/api/descargar/excel/?clues=NACIONAL")
		self.assertEqual(excel.status_code, 200)
		self.assertIn("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", excel["Content-Type"])

		pptx = self.client.get("/api/descargar/pptx/?clues=NACIONAL")
		self.assertEqual(pptx.status_code, 200)
		self.assertIn("application/vnd.openxmlformats-officedocument.presentationml.presentation", pptx["Content-Type"])
