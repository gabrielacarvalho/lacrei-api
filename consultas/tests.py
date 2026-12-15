from datetime import timedelta

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from consultas.models import Consulta
from profissionais.models import Profissional

User = get_user_model()


class ConsultaAPITest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="tester", password="SenhaForte!123")
        self.client.force_authenticate(user=self.user)
        self.lista_url = reverse("consulta-list")

        self.profissional = Profissional.objects.create(
            nome_social="Ana Souza",
            profissao="Psicóloga",
            logradouro="Rua das Flores, 100",
            bairro="Boa Vista",
            cidade="Recife",
            uf="PE",
            cep="50050000",
            email="ana@exemplo.com",
            telefone="81999990000",
        )
        self.semana_que_vem = timezone.now() + timedelta(days=7)

    def criar_consulta(self, **alteracoes):
        dados = {"profissional": self.profissional, "data_hora": self.semana_que_vem}
        dados.update(alteracoes)
        return Consulta.objects.create(**dados)

    # ---------------- CRUD ----------------

    def test_criar_consulta(self):
        dados = {
            "profissional": self.profissional.id,
            "data_hora": self.semana_que_vem.isoformat(),
        }

        resposta = self.client.post(self.lista_url, dados, format="json")

        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Consulta.objects.count(), 1)
        self.assertEqual(resposta.data["status"], "agendada")
        self.assertEqual(resposta.data["profissional_nome"], "Ana Souza")

    def test_listar_consultas(self):
        self.criar_consulta()
        self.criar_consulta(data_hora=self.semana_que_vem + timedelta(hours=1))

        resposta = self.client.get(self.lista_url)

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resposta.data), 2)

    def test_detalhar_consulta(self):
        consulta = self.criar_consulta()
        url = reverse("consulta-detail", args=[consulta.id])

        resposta = self.client.get(url)

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data["profissional"], self.profissional.id)

    def test_atualizar_status_da_consulta(self):
        consulta = self.criar_consulta()
        url = reverse("consulta-detail", args=[consulta.id])

        resposta = self.client.patch(url, {"status": "cancelada"}, format="json")

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        consulta.refresh_from_db()
        self.assertEqual(consulta.status, "cancelada")

    def test_permite_editar_consulta_que_ja_passou(self):
        consulta = self.criar_consulta(data_hora=timezone.now() - timedelta(days=1))
        url = reverse("consulta-detail", args=[consulta.id])

        resposta = self.client.patch(url, {"status": "realizada"}, format="json")

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)

    def test_excluir_consulta(self):
        consulta = self.criar_consulta()
        url = reverse("consulta-detail", args=[consulta.id])

        resposta = self.client.delete(url)

        self.assertEqual(resposta.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Consulta.objects.exists())

    # ---------------- Busca por profissional ----------------

    def test_filtrar_consultas_por_profissional(self):
        outro = Profissional.objects.create(
            nome_social="Bia Lima",
            profissao="Médica",
            logradouro="Av. Central, 50",
            bairro="Centro",
            cidade="Recife",
            uf="PE",
            cep="50010000",
            email="bia@exemplo.com",
            telefone="81988880000",
        )
        self.criar_consulta()
        self.criar_consulta(profissional=outro)

        resposta = self.client.get(self.lista_url, {"profissional": self.profissional.id})

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resposta.data), 1)
        self.assertEqual(resposta.data[0]["profissional"], self.profissional.id)

    def test_filtro_com_id_invalido_retorna_400(self):
        resposta = self.client.get(self.lista_url, {"profissional": "1 OR 1=1"})

        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    # ---------------- Validações ----------------

    def test_campos_obrigatorios_ausentes_retorna_400(self):
        resposta = self.client.post(self.lista_url, {}, format="json")

        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("profissional", resposta.data)
        self.assertIn("data_hora", resposta.data)

    def test_nao_agenda_consulta_no_passado(self):
        dados = {
            "profissional": self.profissional.id,
            "data_hora": (timezone.now() - timedelta(days=1)).isoformat(),
        }

        resposta = self.client.post(self.lista_url, dados, format="json")

        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("data_hora", resposta.data)

    def test_profissional_inexistente_retorna_400(self):
        dados = {"profissional": 9999, "data_hora": self.semana_que_vem.isoformat()}

        resposta = self.client.post(self.lista_url, dados, format="json")

        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("profissional", resposta.data)

    def test_nao_permite_dois_agendamentos_no_mesmo_horario(self):
        self.criar_consulta()
        dados = {
            "profissional": self.profissional.id,
            "data_hora": self.semana_que_vem.isoformat(),
        }

        resposta = self.client.post(self.lista_url, dados, format="json")

        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Consulta.objects.count(), 1)

    def test_status_invalido_retorna_400(self):
        dados = {
            "profissional": self.profissional.id,
            "data_hora": self.semana_que_vem.isoformat(),
            "status": "inventado",
        }

        resposta = self.client.post(self.lista_url, dados, format="json")

        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("status", resposta.data)

    # ---------------- Autenticação ----------------

    def test_sem_token_retorna_401(self):
        self.client.force_authenticate(user=None)

        resposta = self.client.get(self.lista_url)

        self.assertEqual(resposta.status_code, status.HTTP_401_UNAUTHORIZED)
