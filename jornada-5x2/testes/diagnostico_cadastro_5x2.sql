/* ============================================================================
   DIAGNÓSTICO DO CADASTRO — o que o app atual não vê
   ----------------------------------------------------------------------------
   O programa 5x2 confere CÁLCULO: "o valor pago está certo para as horas
   lançadas?". Ele não olha o CADASTRO. Esta consulta cobre essa lacuna.

   Só SELECT. Nenhum DML. Seguro em base de cliente.

   Responde, por funcionário ativo:
     1. a jornada foi trocada para 210?
     2. foi trocada NA DATA CERTA (16/12/2026)?
     3. o histórico registrou a alteração?
     4. há buraco: cadastro 220 mas folha de dezembro já calculada em 210?

   Rodar: sqlcmd -S <servidor> -d <base> -E -W -s "|" -i diagnostico_cadastro_5x2.sql
============================================================================ */

SET NOCOUNT ON;

DECLARE @COL    smallint = 1,
        @ANO    smallint = 2026,
        @MES    smallint = 12,
        @MIN210 smallint = 12600,   -- 210 h em minutos
        @MIN220 smallint = 13200,   -- 220 h em minutos
        @MUD    date     = '2026-12-16';

WITH
/* jornada atual no cadastro */
atual AS (
    SELECT P.CHAPA, RTRIM(P.NOME) AS NOME, P.JORNADAMENSAL AS JORNADA_MIN
      FROM PFUNC P
     WHERE P.CODCOLIGADA = @COL
       AND P.DATADEMISSAO IS NULL
),
/* ultima alteracao de jornada registrada no historico */
hist AS (
    SELECT H.CHAPA,
           H.JORNADA AS JORNADA_HIST,
           H.DTMUDANCA,
           ROW_NUMBER() OVER (PARTITION BY H.CHAPA ORDER BY H.DTMUDANCA DESC) AS ORDEM
      FROM PFHSTSAL H
     WHERE H.CODCOLIGADA = @COL
),
ultima AS (
    SELECT CHAPA, JORNADA_HIST, DTMUDANCA FROM hist WHERE ORDEM = 1
),
/* tem folha em dezembro? */
folha AS (
    SELECT F.CHAPA, COUNT(*) AS EVENTOS
      FROM PFFINANC F
     WHERE F.CODCOLIGADA = @COL AND F.ANOCOMP = @ANO AND F.MESCOMP = @MES
     GROUP BY F.CHAPA
)
SELECT
    A.CHAPA,
    A.NOME,
    A.JORNADA_MIN,
    CASE WHEN A.JORNADA_MIN < 1000 THEN A.JORNADA_MIN
         ELSE A.JORNADA_MIN / 60 END                        AS JORNADA_H,
    ISNULL(U.JORNADA_HIST, -1)                              AS HIST_JORNADA,
    CONVERT(varchar(10), U.DTMUDANCA, 103)                   AS HIST_DATA,
    CASE
      -- jornada menor que a regra antiga: nao deveria ter sido tocada
      WHEN A.JORNADA_MIN < @MIN210 AND A.JORNADA_MIN <> 0
        THEN 'JORNADA MENOR QUE 210 - conferir contrato (parcial/180/150)'

      -- ainda em 220 (ou mais): nao atualizou
      WHEN A.JORNADA_MIN >= @MIN220
        THEN 'NAO ATUALIZADO - cadastro ainda em 220 h'

      -- esta em 210
      WHEN A.JORNADA_MIN = @MIN210 THEN
        CASE
          WHEN U.DTMUDANCA IS NULL
            THEN 'ATUALIZADO SEM HISTORICO - trocaram o cadastro sem registrar em PFHSTSAL'
          WHEN CAST(U.DTMUDANCA AS date) < @MUD
            THEN 'TROCADO ANTES DO DIA 16 - a 1a quinzena sera calculada errada'
          WHEN CAST(U.DTMUDANCA AS date) = @MUD
            THEN 'OK - trocado na data certa'
          ELSE 'TROCADO DEPOIS DO DIA 16 - a 2a quinzena fica errada'
        END

      ELSE 'JORNADA INCOMUM - conferir manualmente'
    END                                                      AS DIAGNOSTICO,
    ISNULL(F.EVENTOS, 0)                                     AS EVENTOS_DEZEMBRO
FROM atual A
LEFT JOIN ultima U ON U.CHAPA = A.CHAPA
LEFT JOIN folha  F ON F.CHAPA = A.CHAPA
ORDER BY
    CASE
      WHEN A.JORNADA_MIN >= @MIN220 THEN 1                    -- mais grave
      WHEN A.JORNADA_MIN = @MIN210
           AND (U.DTMUDANCA IS NULL OR CAST(U.DTMUDANCA AS date) <> @MUD) THEN 2
      WHEN A.JORNADA_MIN < @MIN210 AND A.JORNADA_MIN <> 0 THEN 3
      ELSE 4
    END,
    A.CHAPA;

/* -------------------------------------------------------------------------
   RESUMO — o número que vai para a proposta
   (consulta PFUNC de novo: CTE não sobrevive entre comandos)
------------------------------------------------------------------------- */
SELECT
    COUNT(*)                                                             AS ATIVOS,
    SUM(CASE WHEN JORNADAMENSAL >= @MIN220 THEN 1 ELSE 0 END)             AS AINDA_220,
    SUM(CASE WHEN JORNADAMENSAL = @MIN210 THEN 1 ELSE 0 END)              AS EM_210,
    SUM(CASE WHEN JORNADAMENSAL < @MIN210 AND JORNADAMENSAL <> 0
             THEN 1 ELSE 0 END)                                          AS ABAIXO_210
FROM PFUNC
WHERE CODCOLIGADA = @COL AND DATADEMISSAO IS NULL;
