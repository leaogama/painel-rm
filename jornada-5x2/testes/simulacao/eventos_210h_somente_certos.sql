/* ============================================================================
   EVENTOS 210h — somente os que são praticamente certos
   ----------------------------------------------------------------------------
   DECISÃO: ficam só os 3 eventos que todo cliente de folha usa, confirmados
   pelo movimento da base e pela documentação TOTVS:

     2082  HORA EXTRA 50% 210h            <- de 0082  (142 lançamentos, 17 func.)
     2083  HORA EXTRA 100% 210h           <- de 0083  (38 lançamentos, 13 func.)
     2155  ADICIONAL NOTURNO HORAS NORMAIS 210h  <- de 0155  (62 lanç., 8 func.)

   SAI O 2102 (DSR 210h). Por quê:
     · A base histórica 2009-2011 NÃO tem um único lançamento do 0102. Os 8 que
       existem hoje são do cenário de teste que eu criei ontem.
     · A Central TOTVS é explícita: "o cálculo do Descanso Semanal Remunerado
       (DSR) pode ser realizado por meio do módulo RM Automação de Ponto. Dessa
       forma, o sistema permite configurar e efetuar o cálculo do DSR de maneira
       nativa, sem a necessidade de customizações por fórmula no módulo RM Folha."
     · Ou seja: DSR não é verba que se lança — é cálculo do sistema.

   O QUE FAZ COM O DSR QUE ESTAVA NO 2102
     Remapeia para o 0102 tradicional. O cenário continua com DSR conferível,
     num evento só, como aconteceria de verdade. Nada se perde.

   COMO RODAR  (sem -v o script PARA)
     ensaio:  sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i eventos_210h_somente_certos.sql -v COMMIT=0
     aplicar: sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i eventos_210h_somente_certos.sql -v COMMIT=1
============================================================================ */

SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @COL smallint = 1, @COMMIT bit = $(COMMIT);

PRINT '>>> MODO: ' + CASE WHEN @COMMIT=1 THEN 'APLICAR (commit)' ELSE 'ENSAIO (rollback)' END;
PRINT '';

/* --------------------------------------------------------------------------
   0) ANTES
-------------------------------------------------------------------------- */
PRINT '--- 0) antes ---';
SELECT RTRIM(CODIGO) AS COD, LEFT(RTRIM(DESCRICAO),38) AS DESCRICAO,
       ISNULL((SELECT COUNT(*) FROM PFFINANC F WHERE F.CODCOLIGADA=@COL AND F.CODEVENTO=E.CODIGO),0) AS na_ficha
FROM PEVENTO E WHERE E.CODCOLIGADA=@COL AND E.CODIGO LIKE '2___' ORDER BY E.CODIGO;

BEGIN TRANSACTION;

/* --------------------------------------------------------------------------
   1) DSR da 2ª quinzena funde no evento tradicional 0102
      CUIDADO: o 0102 já existe no mesmo período (1ª quinzena). Trocar o código
      direto violaria a PK. Então: SOMA no 0102 existente e apaga a linha 2102;
      quem só tiver 2102, aí sim troca o código.
-------------------------------------------------------------------------- */
-- 1a) quem tem os dois: soma o valor no 0102
UPDATE F SET F.VALOR = ISNULL(F.VALOR,0) + ISNULL(G.VALOR,0)
  FROM PFFINANC F
  JOIN PFFINANC G
    ON G.CODCOLIGADA = F.CODCOLIGADA AND G.CHAPA = F.CHAPA
   AND G.ANOCOMP = F.ANOCOMP AND G.MESCOMP = F.MESCOMP AND G.NROPERIODO = F.NROPERIODO
   AND G.CODEVENTO = '2102'
 WHERE F.CODCOLIGADA=@COL AND F.CODEVENTO = '0102';
PRINT '1a) valores somados no 0102: ' + CAST(@@ROWCOUNT AS varchar) + ' linhas';

-- 1b) apaga as linhas 2102 que já foram somadas
DELETE G FROM PFFINANC G
 WHERE G.CODCOLIGADA=@COL AND G.CODEVENTO = '2102'
   AND EXISTS (SELECT 1 FROM PFFINANC F
                WHERE F.CODCOLIGADA = G.CODCOLIGADA AND F.CHAPA = G.CHAPA
                  AND F.ANOCOMP = G.ANOCOMP AND F.MESCOMP = G.MESCOMP
                  AND F.NROPERIODO = G.NROPERIODO AND F.CODEVENTO = '0102');
PRINT '1b) linhas 2102 somadas e removidas: ' + CAST(@@ROWCOUNT AS varchar);

-- 1c) quem só tinha 2102: troca o código (não colide)
UPDATE PFFINANC SET CODEVENTO = '0102'
 WHERE CODCOLIGADA=@COL AND CODEVENTO = '2102';
PRINT '1c) ficha 2102 -> 0102 (remanescente): ' + CAST(@@ROWCOUNT AS varchar);

-- 1d) ponto: o DSR não tem batida de ponto, mas garante
UPDATE AMOVFUNDIA SET CODEVE = '0102'
 WHERE CODCOLIGADA=@COL AND CODEVE = '2102';
PRINT '1d) ponto 2102 -> 0102: ' + CAST(@@ROWCOUNT AS varchar);

/* --------------------------------------------------------------------------
   2) REMOVE O EVENTO 2102 E A FÓRMULA DELE
-------------------------------------------------------------------------- */
DELETE FROM PEVENTO  WHERE CODCOLIGADA=@COL AND CODIGO = '2102';
PRINT '2) evento 2102 removido: ' + CAST(@@ROWCOUNT AS varchar);

DELETE FROM GFORMULA WHERE CODCOLIGADA=@COL AND APLICACAO='P' AND CODIGO = '2102';
PRINT '2b) fórmula 2102 removida: ' + CAST(@@ROWCOUNT AS varchar);

/* --------------------------------------------------------------------------
   3) CONFERÊNCIA
-------------------------------------------------------------------------- */
PRINT '';
PRINT '--- 3) depois ---';
SELECT 'eventos 210h (deve ser 3)' AS item, CAST(COUNT(*) AS varchar) AS n FROM PEVENTO WHERE CODCOLIGADA=@COL AND CODIGO LIKE '2___'
UNION ALL SELECT 'formulas 210h (deve ser 3)', CAST(COUNT(*) AS varchar) FROM GFORMULA WHERE CODCOLIGADA=@COL AND APLICACAO='P' AND CODIGO LIKE '2___'
UNION ALL SELECT 'existe 2102? (deve ser 0)', CAST(COUNT(*) AS varchar) FROM PEVENTO WHERE CODCOLIGADA=@COL AND CODIGO='2102'
UNION ALL SELECT 'ficha nos 210h', CAST(COUNT(*) AS varchar) FROM PFFINANC WHERE CODCOLIGADA=@COL AND CODEVENTO LIKE '2___'
UNION ALL SELECT 'ficha no 0102 (DSR)', CAST(COUNT(*) AS varchar) FROM PFFINANC WHERE CODCOLIGADA=@COL AND CODEVENTO='0102'
UNION ALL SELECT 'tradicionais 1a quinzena', CAST(COUNT(*) AS varchar) FROM PFFINANC WHERE CODCOLIGADA=@COL AND ANOCOMP=2026 AND MESCOMP=12 AND CODEVENTO IN ('0082','0083','0155')
UNION ALL SELECT 'folha historica <2026 intacta', CAST(COUNT(*) AS varchar) FROM PFFINANC WHERE CODCOLIGADA=@COL AND ANOCOMP<2026;

PRINT '';
PRINT '--- os 3 eventos 210h que ficam ---';
SELECT RTRIM(E.CODIGO) AS COD, RTRIM(E.DESCRICAO) AS DESCRICAO,
       CAST(E.PROVDESCBASE AS varchar(2)) AS TIPO, E.PRIORIDADE AS PRIO,
       RTRIM(E.FORMULAVALOR) AS FORM,
       LEFT(REPLACE(CAST(F.TEXTO AS varchar(200)),CHAR(13),' '),50) AS CALCULO
  FROM PEVENTO E
  LEFT JOIN GFORMULA F ON F.CODCOLIGADA=E.CODCOLIGADA AND F.APLICACAO='P' AND F.CODIGO=E.FORMULAVALOR
 WHERE E.CODCOLIGADA=@COL AND E.CODIGO LIKE '2___'
 ORDER BY E.CODIGO;

PRINT '';
IF @COMMIT = 1
BEGIN
    COMMIT TRANSACTION;
    PRINT '>>> COMMIT — 3 eventos 210h. O DSR voltou para o 0102 tradicional.';
END
ELSE
BEGIN
    ROLLBACK TRANSACTION;
    PRINT '>>> ROLLBACK — nada foi alterado. Use -v COMMIT=1.';
END
