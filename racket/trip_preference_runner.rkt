#lang racket

(require
 json
 "trip_preference_dsl.rkt")


;; ============================================================
;; VOYAMESH TRIP PREFERENCE DSL RUNNER
;; ============================================================
;;
;; Python sends a Trip Preference DSL program through stdin.
;;
;; Example input:
;;
;; (trip-preferences
;;   (interests Art History Food)
;;   (max-activity-cost 75)
;;   (minimum-rating 4.0)
;;   (pace relaxed)
;;   (priority Food))
;;
;; The DSL interpreter validates the program and this runner
;; returns the interpreted preferences as JSON.
;; ============================================================


(define (run)

  ;; Read one Racket expression from stdin.
  (define program
    (read))

  ;; Make sure something was actually received.
  (when (eof-object? program)

    (error
     'voyamesh-dsl
     "no Trip Preference DSL program was provided"))

  ;; Interpret the DSL.
  (define preferences
    (interpret-trip-preferences
     program))

  ;; Return JSON only.
  ;;
  ;; This is important because Python expects stdout
  ;; to contain machine-readable JSON.
  (write-json
   preferences)

  (newline))


(module+ main
  (run))