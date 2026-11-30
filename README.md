# Q-TRADER 50

Painel educativo para análise técnica de ações, pensado para utilização em telemóvel.

## O que faz esta versão
- Importa ficheiros CSV com `Date`, `Ticker`, `Close` e opcionalmente `Volume`.
- Calcula MM20, MM50, RSI(14), MACD e momentum de 20 sessões.
- Apresenta uma pontuação educativa simplificada (0–100).
- Permite descarregar o resumo em CSV.

## Limitações importantes
- Não obtém cotações em direto.
- Não se liga à XTB nem a qualquer corretora.
- Não envia notificações.
- Não executa ordens nem dá recomendações de compra ou venda.
- São necessárias pelo menos 60 sessões por ticker.

## Executar
Instalar dependências com `pip install -r requirements.txt` e iniciar com `streamlit run app.py`.
